# Web app

React app in `web/`, FastAPI in `api/`. Restoration itself is still `src/restoration_service.py`.

## Run on this computer
```bash
pip install -r requirements-api.txt                 # after torch and requirements.txt
python scripts/download_pretrained.py               # optional: faces, upscaling, colour (about 575 MB)
cd web && npm ci && npm run build && cd ..          # Node 18 or newer
uvicorn api.main:app --port 8000 --no-access-log    # open http://localhost:8000
```
While editing the interface, run `npm run dev` in `web/` next to the API.

## Run with Docker
```bash
docker compose up --build        # open http://localhost:8000
```
The image has no weights; it reads them from `./checkpoints`.

## Publish it
The camera and "Install app" need **HTTPS** (localhost is exempt). Put an HTTPS proxy in front, for example `caddy reverse-proxy --from photos.example.com --to 127.0.0.1:8000`. Set `FORWARDED_ALLOW_IPS` to the proxy's address, otherwise all visitors share one rate limit. Use one server process: photos and jobs live in its memory. There are no user accounts; a result can be opened by anyone who has its long random address.

## Engines
Only engines whose files are in `checkpoints/` are shown: `pix2pix.pth` (Pix2Pix); `vae1.pth`, `vae2.pth` and `map_full.pth`, `map_local.pth` or `map_nofuse.pth` (latent); `scratch_unet.pth` (AI scratch detector). Without them, only OpenCV and enhancement run.

## Privacy and limits
Photos and results stay in memory and are deleted after one hour, on request, or on restart. Location and camera data are removed. Feedback saves the date, the vote and the settings in `data/feedback.jsonl`.

| Variable (`PHOTOREVIVE_...`) | Default |
|---|---|
| `TTL_SECONDS` | 3600 |
| `MAX_STORE_MB` | 1024 |
| `UPLOADS_PER_MINUTE` / `JOBS_PER_MINUTE` | 60 / 20 |
| `MAX_QUEUE` / `MAX_JOBS_PER_CLIENT` | 20 / 3 |
| `DATA_DIR` | `data` |

One job runs at a time. Cancelling is immediate for the user; a model step already running finishes in the background first.
