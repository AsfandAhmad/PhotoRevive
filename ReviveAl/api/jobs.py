"""Background jobs with real progress events, cancellation and expiry.

A job function calls ctx.stage(...) as it works; each call is one event the browser receives over SSE.
Work runs one job at a time (the models share memory), the rest wait in a queue.
"""
import logging
import queue
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

STAGES = {"queued": "Waiting", "scratches": "Finding scratches", "restoring": "Restoring", "colorizing": "Adding colour",
          "faces": "Enhancing faces", "upscaling": "Upscaling", "packing": "Preparing download", "done": "Done"}
WEIGHTS = {"scratches": 1, "restoring": 4, "colorizing": 3, "faces": 5, "upscaling": 5, "packing": 0.5}
FINAL = ("done", "error", "cancelled")


class JobCancelled(BaseException):
    """Raised inside a running job. BaseException, so `except Exception` in the pipeline cannot swallow it."""


class QueueFull(RuntimeError):
    """Too many jobs waiting."""


@dataclass
class Job:
    kind: str
    client: str
    created: float
    id: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    state: str = "queued"
    events: List[dict] = field(default_factory=list)
    result: Dict[str, Any] = field(default_factory=dict)       # JSON-safe summary
    images: Dict[str, bytes] = field(default_factory=dict)     # name -> PNG / ZIP bytes
    name: str = ""                                             # user's file name, never logged
    feedback: Optional[str] = None
    feedback_info: dict = field(default_factory=dict)
    cancel: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def finished(self) -> bool:
        return self.state in FINAL

    def emit(self, state: str, stage: str, percent: float, message: str = "", **extra) -> bool:
        """Append one event. Nothing can follow a final event, and the percentage never goes backwards."""
        with self.lock:
            if self.finished:
                return False
            last = self.events[-1]["percent"] if self.events else 0
            self.state = state
            self.events.append(dict(seq=len(self.events) + 1, state=state, stage=stage, label=STAGES.get(stage, stage),
                                    percent=round(max(last, min(float(percent), 100.0)), 1), message=message, **extra))
            return True


class Context:
    """What a job function sees: report progress, notice cancellation."""

    def __init__(self, job: Job):
        self.job = job
        self.plan: List[str] = []
        self.offset, self.span = 0.0, 100.0
        self.extra: dict = {}

    def set_plan(self, stages: List[str], part: int = 0, parts: int = 1, **extra):
        """The stages this job will really run, used to weight the bar. part/parts: one photo of a batch."""
        self.plan, self.span, self.offset = stages, 99.0 / parts, 99.0 * part / parts
        self.extra = extra

    def check(self):
        if self.job.cancel.is_set():
            raise JobCancelled()

    def stage(self, stage: str, fraction: float = 0.0, message: str = ""):
        self.check()
        total = sum(WEIGHTS[s] for s in self.plan)
        before = sum(WEIGHTS[s] for s in self.plan[:self.plan.index(stage)])
        share = (before + WEIGHTS[stage] * min(max(fraction, 0.0), 1.0)) / total
        self.job.emit("running", stage, self.offset + self.span * share, message, **self.extra)


JobFn = Callable[[Context], Tuple[dict, Dict[str, bytes]]]


class JobManager:
    def __init__(self, ttl: float, max_queue: int, max_per_client: int, max_bytes: int,
                 safe_errors: tuple = (), clock: Callable[[], float] = time.time):
        self.ttl, self.max_queue, self.max_per_client, self.max_bytes = ttl, max_queue, max_per_client, max_bytes
        self.safe_errors, self.clock = safe_errors, clock
        self._jobs: Dict[str, Job] = {}
        self._queue: "queue.Queue" = queue.Queue()
        self._lock = threading.Lock()
        threading.Thread(target=self._work, name="photorevive-worker", daemon=True).start()

    def submit(self, kind: str, client: str, fn: JobFn, name: str = "", feedback_info: Optional[dict] = None) -> Job:
        with self._lock:
            active = [j for j in self._jobs.values() if not j.finished]
            if len(active) >= self.max_queue:
                raise QueueFull("The server is busy. Please try again in a minute.")
            if sum(j.client == client for j in active) >= self.max_per_client:
                raise QueueFull("You already have several photos in progress. Wait for one to finish or cancel it.")
            job = Job(kind, client, self.clock(), name=name, feedback_info=feedback_info or {})
            self._jobs[job.id] = job
        job.emit("queued", "queued", 0, "Waiting for a free slot" if active else "Starting")
        self._queue.put((job, fn))
        return job

    def get(self, job_id: str) -> Optional[Job]:
        job = self._jobs.get(job_id)
        return job if job and self.clock() - job.created < self.ttl else None

    def cancel(self, job: Job):
        """The user sees 'cancelled' at once; the worker stops at its next progress report."""
        job.cancel.set()
        if job.emit("cancelled", "queued", 0, "Cancelled"):
            logger.info("Job cancelled: kind=%s", job.kind)

    def delete(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.pop(job_id, None)
        if job:
            self.cancel(job)
            job.images.clear()
        return job is not None

    def sweep(self) -> int:
        now = self.clock()
        old = [j.id for j in list(self._jobs.values()) if now - j.created >= self.ttl]
        removed = sum(self.delete(i) for i in old)
        if removed:
            logger.info("Expired: %d jobs deleted", removed)
        return removed

    def used_bytes(self) -> int:
        return sum(len(b) for j in list(self._jobs.values()) for b in list(j.images.values()))

    def _work(self):
        while True:
            job, fn = self._queue.get()
            if job.finished:
                continue
            t0 = time.time()
            try:
                result, images = fn(Context(job))
                if self.used_bytes() + sum(map(len, images.values())) > self.max_bytes:
                    job.emit("error", "done", 0, "The server is out of space for results. Please try again later.")
                    continue
                with job.lock:                      # a cancelled job must not keep its images
                    if not job.finished:
                        job.result, job.images = result, images
                if job.emit("done", "done", 100, "Done"):
                    logger.info("Job finished: kind=%s in %.1fs", job.kind, time.time() - t0)
            except JobCancelled:
                logger.info("Job stopped after cancellation: kind=%s after %.1fs", job.kind, time.time() - t0)
            except self.safe_errors as exc:
                logger.warning("Job failed with a handled error: kind=%s type=%s", job.kind, type(exc).__name__)
                job.emit("error", "done", 0, str(exc))
            except Exception as exc:                # the worker must survive any job
                logger.exception("Job crashed: kind=%s", job.kind)
                job.emit("error", "done", 0, f"Something went wrong on the server ({type(exc).__name__}).")
