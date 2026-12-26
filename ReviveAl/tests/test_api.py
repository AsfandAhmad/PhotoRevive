"""API tests. The third-party models are replaced by a fake; restoration uses the real service (OpenCV engines)."""
import base64
import io
import json
import logging
import threading
import time
import zipfile

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.jobs import Context, Job, JobCancelled, JobManager
from api.main import create_app
from api.pipeline import Extras, auto_options, stages_for
from api.settings import ROOT, Settings
from api.store import RateLimiter, Store, StoreFull
from src.enhancers import EnhancerError
from src.restoration_service import RestorationService, RestoreOptions


class FakeEnhancers:
    def __init__(self, available=True):
        self.available = available
        self.gate = None                 # set to an Event to hold a job inside the face step

    def status(self):
        return {k: dict(label=k, available=self.available, missing=[]) for k in ("faces", "upscale", "colorize")}

    def colorize(self, img, progress=None):
        progress(0.5, "colour")
        return img

    def restore_faces(self, img, progress=None, strength=0.8):
        progress(0.0, "Face 1 of 1")
        if self.gate:
            self.gate.wait(10)
        progress(1.0, "Faces done")
        return img, 1

    def upscale(self, img, scale=2, progress=None):
        for i in range(4):
            progress(i / 4, f"Part {i + 1} of 4")
        if img.shape[0] == 77:
            raise EnhancerError("too large to upscale")
        return cv2.resize(img, None, fx=scale, fy=scale)


@pytest.fixture(scope="module")
def service():
    return RestorationService("cpu")


@pytest.fixture
def make(service, tmp_path):
    clients = []

    def build(enh=None, **settings):
        cfg = Settings(data_dir=tmp_path / "data", web_dir=tmp_path / "web", **settings)
        c = TestClient(create_app(cfg, service, enh or FakeEnhancers()), raise_server_exceptions=False)
        clients.append(c)
        return c
    return build


@pytest.fixture
def api(make):
    return make()


def picture(w=120, h=90, fmt="PNG"):
    y, x = np.mgrid[0:h, 0:w]
    img = np.dstack([x * 200 // w + 20, y * 200 // h + 20, np.full_like(x, 90)]).astype(np.uint8)
    img[:, w // 2] = 255
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, fmt)
    return buf.getvalue()


def add(api, name="grandma_1950.png", data=None):
    r = api.post("/api/uploads", files={"file": (name, data or picture())})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def events(api, job_id):
    text = api.get(f"/api/jobs/{job_id}/events").text
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def run(api, kind, **body):
    r = api.post(f"/api/jobs/{kind}", json=body)
    assert r.status_code == 202, r.text
    return r.json()["job_id"], events(api, r.json()["job_id"])


# ---- information
def test_config_hides_engines_without_weights(api, service):
    cfg = api.get("/api/config").json()
    usable = {k for k, v in service.engine_status().items() if v["available"]}
    assert {e["id"] for e in cfg["engines"]} == usable >= {"classical", "enhance_only"}
    assert "missing" not in json.dumps(cfg)


def test_features_without_weights_are_reported_and_refused(make):
    api = make(FakeEnhancers(available=False))
    assert not any(api.get("/api/config").json()["features"].values())
    r = api.post("/api/jobs/restore", json=dict(upload_id=add(api), extras=dict(faces=True)))
    assert r.status_code == 409


def test_published_results_match_the_report(api):
    report = (ROOT / "docs" / "REPORT.md").read_text(encoding="utf-8").replace("*", "")
    data = api.get("/api/results").json()
    assert len(data["tables"]) == 2
    for table in data["tables"]:
        for r in table["rows"]:
            assert f"| {r['psnr']:.2f} | {r['ssim']:.3f} | {r['lpips']:.3f} | {r['fid']:.1f} |" in report, r["method"]
    assert f"| {data['detector']['f1']} | {data['detector']['iou']} |" in report


# ---- uploads
def test_upload_preview_and_delete(api):
    uid = add(api)
    r = api.get(f"/api/uploads/{uid}/preview")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["cache-control"] == "no-store"
    assert api.delete(f"/api/uploads/{uid}").status_code == 204
    gone = api.get(f"/api/uploads/{uid}/preview")
    assert gone.status_code == 404 and "one hour" in gone.json()["error"]["message"]


@pytest.mark.parametrize("data", [b"", b"hello", b"%PDF-1.4 not a picture", b"<svg xmlns='http://www.w3.org/2000/svg'/>"])
def test_non_images_are_rejected_with_advice(api, data):
    r = api.post("/api/uploads", files={"file": ("x.jpg", data)})
    assert r.status_code in (400, 422) and r.json()["error"]["message"] and r.json()["error"]["advice"]


def test_decodable_but_unlisted_type_is_rejected(api):
    assert api.post("/api/uploads", files={"file": ("x.png", picture(fmt="PPM"))}).status_code == 400


def test_body_limit_applies_with_and_without_content_length(make):
    api = make(max_body_mb=1)
    big = b"0" * (1_200_000)
    assert api.post("/api/uploads", files={"file": ("x.png", big)}).status_code == 413

    def chunks():
        yield b'--b\r\nContent-Disposition: form-data; name="file"; filename="x.png"\r\n\r\n'
        for _ in range(12):
            yield b"0" * 100_000
        yield b"\r\n--b--\r\n"
    r = api.post("/api/uploads", content=chunks(), headers={"Content-Type": "multipart/form-data; boundary=b"})
    assert r.status_code == 413


def test_metadata_is_removed_from_stored_photos(api):
    im, exif = Image.new("RGB", (64, 64), "red"), Image.Exif()
    exif[0x010F] = "SecretCameraMaker"
    buf = io.BytesIO()
    im.save(buf, "JPEG", exif=exif)
    uid = add(api, data=buf.getvalue())
    assert b"SecretCameraMaker" not in api.app.state.store.get(uid).data


# ---- restore
def test_restore_reports_real_stages_in_order_and_result(api):
    job, ev = run(api, "restore", upload_id=add(api), options=dict(engine="classical"),
                  extras=dict(colorize=True, faces=True, upscale=2))
    seen = list(dict.fromkeys(e["stage"] for e in ev))
    assert seen == ["queued", "scratches", "restoring", "colorizing", "faces", "upscaling", "packing", "done"]
    pct = [e["percent"] for e in ev]
    assert pct == sorted(pct) and pct[-1] == 100 and max(pct[:-1]) < 100
    state = api.get(f"/api/jobs/{job}").json()
    assert (state["result"]["width"], state["result"]["height"]) == (240, 180)
    assert any("may not match the person" in n for n in state["result"]["notes"])
    after = api.get(f"/api/jobs/{job}/images/after", params=dict(format="jpeg", download=True))
    assert after.headers["content-disposition"] == 'attachment; filename="grandma_1950_restored.jpg"'
    assert Image.open(io.BytesIO(after.content)).size == (240, 180)


def test_only_requested_stages_are_shown(api):
    _, ev = run(api, "restore", upload_id=add(api), options=dict(engine="enhance_only", remove_damage=False))
    assert {e["stage"] for e in ev} == {"queued", "restoring", "packing", "done"}


def test_auto_restore_explains_its_choices(api):
    job, ev = run(api, "restore", upload_id=add(api), auto=True)
    assert ev[-1]["state"] == "done"
    assert any(s.startswith("Engine:") for s in api.get(f"/api/jobs/{job}").json()["result"]["steps"])


def test_crop_and_rotate_are_applied(api):
    job, _ = run(api, "restore", upload_id=add(api), transform=dict(quarter_turns=1, keep_x=[0, 50]))
    r = api.get(f"/api/jobs/{job}").json()["result"]
    assert (r["width"], r["height"]) == (45, 120)


def test_edited_mask_is_used(api):
    uid = add(api)
    m = api.post("/api/mask", json=dict(upload_id=uid)).json()
    assert (m["width"], m["height"]) == (120, 90)
    buf, white = io.BytesIO(), np.zeros((90, 120), np.uint8)
    white[:45] = 255
    Image.fromarray(white).save(buf, "PNG")
    url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    job, _ = run(api, "restore", upload_id=uid, mask=url)
    assert api.get(f"/api/jobs/{job}").json()["result"]["mask_percent"] == 50.0
    for bad in ("data:image/png;base64,AAAA", "http://x/y.png", url[:62]):
        assert api.post("/api/jobs/restore", json=dict(upload_id=uid, mask=bad)).status_code == 400


@pytest.mark.parametrize("change", [dict(options=dict(denoise=5)), dict(options=dict(engine="nope")), dict(extra=1),
                                    dict(extras=dict(upscale=3)), dict(upload_id="../../etc/passwd"),
                                    dict(transform=dict(keep_x=[0]))])
def test_invalid_requests_are_rejected(api, change):
    r = api.post("/api/jobs/restore", json={**dict(upload_id=add(api)), **change})
    assert r.status_code == 422 and r.json()["error"]["message"]


def test_failed_enhancer_gives_a_clear_error(api):
    _, ev = run(api, "restore", upload_id=add(api, data=picture(100, 77)), extras=dict(upscale=2))
    assert ev[-1]["state"] == "error" and "too large to upscale" in ev[-1]["message"] and ev[-1]["advice"]


def test_cancel_is_immediate_and_leaves_no_images(make):
    enh = FakeEnhancers()
    enh.gate = threading.Event()
    api = make(enh)
    job = api.post("/api/jobs/restore", json=dict(upload_id=add(api), extras=dict(faces=True))).json()["job_id"]
    deadline = time.time() + 10
    while api.get(f"/api/jobs/{job}").json()["stage"] != "faces" and time.time() < deadline:
        time.sleep(0.02)
    assert api.post(f"/api/jobs/{job}/cancel").status_code == 204
    assert events(api, job)[-1]["state"] == "cancelled"
    enh.gate.set()
    enh.gate = None
    _, ev = run(api, "restore", upload_id=add(api))        # the worker is free again
    assert ev[-1]["state"] == "done"
    state = api.get(f"/api/jobs/{job}").json()
    assert state["state"] == "cancelled" and state["images"] == []


def test_events_resume_after_a_dropped_connection(api):
    job, ev = run(api, "restore", upload_id=add(api))
    text = api.get(f"/api/jobs/{job}/events", headers={"Last-Event-ID": str(len(ev) - 1)}).text
    assert text.count("data: ") == 1 and '"done"' in text


# ---- compare and batch
def test_compare_runs_each_engine(api):
    job, ev = run(api, "compare", upload_id=add(api), engines=["classical", "enhance_only"])
    state = api.get(f"/api/jobs/{job}").json()
    assert ev[-1]["state"] == "done" and state["images"] == ["before", "classical", "enhance_only"]
    assert all(r["seconds"] >= 0 for r in state["result"]["engines"])


def test_compare_needs_two_different_engines(api):
    for engines in (["classical"], ["classical", "classical"]):
        assert api.post("/api/jobs/compare", json=dict(upload_id=add(api), engines=engines)).status_code == 422


def test_batch_zip_and_item_progress(api):
    ids = [add(api, "a.png"), add(api, "a.png"), add(api, "b.png", picture(100, 77))]
    job, ev = run(api, "batch", upload_ids=ids, format="PNG", extras=dict(upscale=2))
    assert {e["item"] for e in ev if "item" in e} == {0, 1, 2}
    rows = api.get(f"/api/jobs/{job}").json()["result"]["rows"]
    assert [r["status"] for r in rows] == ["done", "done", "failed"]
    r = api.get(f"/api/jobs/{job}/images/zip")
    assert zipfile.ZipFile(io.BytesIO(r.content)).namelist() == ["a_restored.png", "a_restored_2.png"]


def test_batch_size_limit(api):
    assert api.post("/api/jobs/batch", json=dict(upload_ids=["x" * 32] * 21)).status_code == 422


# ---- scan
def test_scan_finds_and_flattens_a_print(api):
    table = np.full((600, 800, 3), 40, np.uint8)
    quad = np.array([[180, 90], [640, 130], [610, 500], [150, 450]], np.int32)
    cv2.fillPoly(table, [quad], (225, 215, 190))
    buf = io.BytesIO()
    Image.fromarray(table).save(buf, "PNG")
    uid = add(api, "print.png", buf.getvalue())
    found = np.array(api.post("/api/scan/detect", json=dict(upload_id=uid)).json()["corners"]) * [800, 600]
    assert np.abs(found - quad).max() < 12
    out = api.post("/api/scan", json=dict(upload_id=uid, remove_glare=False)).json()
    flat = cv2.imdecode(np.frombuffer(api.app.state.store.get(out["id"]).data, np.uint8), cv2.IMREAD_COLOR)
    assert abs(out["width"] - 462) < 15 and flat[20:-20, 20:-20].min() > 150


def test_scan_without_a_print_says_so(api):
    out = api.post("/api/scan", json=dict(upload_id=add(api, data=picture(300, 200)))).json()
    assert (out["width"], out["height"]) == (300, 200) and "not found" in out["notes"][0]


# ---- privacy and safety
def test_everything_expires(make):
    api = make(ttl_seconds=3600)
    uid = add(api)
    job, _ = run(api, "restore", upload_id=uid)
    now = time.time() + 3601
    api.app.state.store.clock = api.app.state.jobs.clock = lambda: now
    assert api.get(f"/api/uploads/{uid}/preview").status_code == 404       # already refused before the sweep
    assert api.get(f"/api/jobs/{job}").status_code == 404
    api.app.state.sweep()
    assert len(api.app.state.store) == 0 and api.app.state.store.used_bytes == 0 and not api.app.state.jobs._jobs


def test_scan_does_not_extend_the_lifetime(api):
    uid = add(api)
    new = api.post("/api/scan", json=dict(upload_id=uid)).json()["id"]
    store = api.app.state.store
    assert store.get(new).created == store.get(uid).created


def test_rate_limit(make):
    api = make(uploads_per_minute=2)
    add(api), add(api)
    r = api.post("/api/uploads", files={"file": ("x.png", picture())})
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0


def test_file_names_never_reach_the_logs(api, caplog):
    with caplog.at_level(logging.DEBUG):
        run(api, "restore", upload_id=add(api, "very_private_name.png"))
        run(api, "batch", upload_ids=[add(api, "very_private_name.png")])
        api.post("/api/uploads", files={"file": ("very_private_name.png", b"broken")})
    ours = [r.getMessage() for r in caplog.records if not r.name.startswith("httpx")]
    assert ours and not any("very_private_name" in m for m in ours)


def test_feedback_is_stored_once_without_identifying_data(api, tmp_path):
    job, _ = run(api, "restore", upload_id=add(api))
    assert api.post(f"/api/jobs/{job}/feedback", json=dict(vote="up")).status_code == 204
    assert api.post(f"/api/jobs/{job}/feedback", json=dict(vote="down")).status_code == 409
    saved = (tmp_path / "data" / "feedback.jsonl").read_text()
    row = json.loads(saved)
    assert row["vote"] == "up" and row["engine"] == "classical"
    assert "grandma" not in saved and job not in saved and "testclient" not in saved


def test_static_files_cannot_escape_the_web_folder(api, tmp_path):
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("<title>app</title>")
    (tmp_path / "secret.txt").write_text("secret")
    assert "app" in api.get("/compare").text
    assert "secret" not in api.get("/%2e%2e/secret.txt").text
    assert api.get("/api/nothing").status_code == 404 and api.get("/assets/none.js").status_code == 404
    assert "default-src 'self'" in api.get("/").headers["content-security-policy"]


# ---- units
def test_store_limit_and_rate_limiter_window():
    s = Store(10, 100)
    s.put(b"x" * 90)
    with pytest.raises(StoreFull):
        s.put(b"x" * 20)
    now = [0.0]
    r = RateLimiter(lambda: now[0])
    assert r.check("a", "job", 1) == 0 and r.check("a", "job", 1) > 0 and r.check("b", "job", 1) == 0
    now[0] = 61
    assert r.check("a", "job", 1) == 0


def test_job_survives_crash_and_limits_per_client():
    m = JobManager(60, 10, 1, 10 ** 6)
    gate = threading.Event()

    def boom(ctx):
        gate.wait(5)
        raise KeyError("x")
    job = m.submit("t", "me", boom)
    with pytest.raises(RuntimeError):
        m.submit("t", "me", boom)
    gate.set()
    deadline = time.time() + 5
    while not job.finished and time.time() < deadline:
        time.sleep(0.01)
    assert job.state == "error" and "KeyError" in job.events[-1]["message"]


def test_cancellation_passes_through_the_restoration_service(service):
    job = Job("t", "me", 0)
    ctx = Context(job)
    ctx.set_plan(["restoring"])

    def cancelling(f, m):
        job.cancel.set()
        ctx.check()
    with pytest.raises(JobCancelled):
        service.restore(np.zeros((64, 64, 3), np.uint8), RestoreOptions(engine="classical"), progress=cancelling)


def test_auto_options_react_to_the_photo(service):
    status = service.engine_status()
    rng = np.random.default_rng(0)
    ramp = np.repeat(np.tile(np.linspace(0, 255, 256), (256, 1))[..., None], 3, 2)
    clean, _ = auto_options(ramp.astype(np.uint8), status)
    noisy, _ = auto_options(np.clip(ramp + rng.normal(0, 20, ramp.shape), 0, 255).astype(np.uint8), status)
    faded, _ = auto_options((ramp * 0.3 + [120, 100, 70]).astype(np.uint8), status)
    assert noisy.denoise > clean.denoise and faded.contrast > clean.contrast
    assert faded.white_balance and not clean.white_balance
    assert stages_for(clean, Extras()) == ["scratches", "restoring"]


def test_first_upload_of_a_fresh_process_is_accepted():
    """Pillow registers its formats lazily; the allowed list must not be read before that."""
    import subprocess
    import sys
    code = ("import api.main as m\nfrom PIL import Image\n"
            "assert {'JPEG', 'PNG', 'WEBP', 'TIFF'} <= {f for f in m.FORMATS if f in Image.OPEN}")
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True, timeout=60)


def test_large_uploads_are_not_written_to_disk(api, monkeypatch):
    import tempfile
    rolled = []
    real = tempfile.SpooledTemporaryFile.rollover
    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "rollover", lambda self: (rolled.append(1), real(self)))
    noise = np.random.default_rng(0).integers(0, 256, (900, 900, 3), np.uint8)
    buf = io.BytesIO()
    Image.fromarray(noise).save(buf, "PNG")
    assert buf.tell() > 2_000_000
    add(api, data=buf.getvalue())
    assert not rolled
