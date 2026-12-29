# Beastmaster QA daemon deploy

This is the runnable deploy path for the isolated player/observer harness on Beastmaster.
It does **not** claim live Tol Manor qualification. GPU0 stays on existing workloads.
Never `pkill chrome`. Never start a second browser if one QA Chromium is already running.
A deploy must not disturb an existing daemon unless the operator stops it first.

Suggested checkout: `/home/patrick/templu-qa`.
System Python on Beastmaster is 3.14 (`/usr/bin/python3`).
Player port `19881`, observer port `19882`. Legacy `19876` stays blocked.
Browser GPU is GPU1 (`TEMPLU_GPU=1`, `/dev/dri/renderD129`).

## 0. Check that nothing already owns the ports

```sh
ss -ltnp | grep -E '19881|19882' || true
```

If either port is listening, stop only after the operator decides to replace that daemon:

```sh
systemctl --user stop templu-qa-watchdog.service templu-qa-daemon.service
```

Do not kill Chrome as part of deploy.

## 1. Checkout and Python deps

```sh
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng
mkdir -p /home/patrick/templu-qa
# If the tree is not already there:
# git clone <repo-url> /home/patrick/templu-qa
cd /home/patrick/templu-qa
git fetch origin
git checkout cursor/playtest-contract-enforcement-2fcf
/usr/bin/python3 -m pip install -r tools/qa_harness/requirements-motor.txt playwright==1.58.0
/usr/bin/python3 -m playwright install chromium
```

## 2. Tokens and EnvironmentFile (mode 600)

```sh
mkdir -p /home/patrick/.config/templu-qa /home/patrick/.cache/templu-runs
umask 077
PLAYER_TOKEN=$(/usr/bin/python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
OBSERVER_TOKEN=$(/usr/bin/python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
cat > /home/patrick/.config/templu-qa/daemon.env <<EOF
TEMPLU_QA_ROOT=/home/patrick/templu-qa
TEMPLU_PLAYER_TOKEN=${PLAYER_TOKEN}
TEMPLU_OBSERVER_TOKEN=${OBSERVER_TOKEN}
TEMPLU_QA_RUN_ID=
TEMPLU_GPU=1
TEMPLU_GPU1_RENDER_NODE=/dev/dri/renderD129
EGL_PLATFORM=gbm
__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
TEMPLU_REQUIRE_TOKENS=1
EOF
chmod 600 /home/patrick/.config/templu-qa/daemon.env
```

Keep the observer token out of the Runtime Player environment.

## 3. Install user units

Edit `WorkingDirectory=` in both unit files if the checkout is not `/home/patrick/templu-qa`.

```sh
mkdir -p /home/patrick/.config/systemd/user
cp /home/patrick/templu-qa/tools/qa_harness/systemd/templu-qa-daemon.service /home/patrick/.config/systemd/user/
cp /home/patrick/templu-qa/tools/qa_harness/systemd/templu-qa-watchdog.service /home/patrick/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now templu-qa-daemon.service
systemctl --user status templu-qa-daemon.service --no-pager
```

Confirm the daemon printed `"status": "ready"` and that ports 19881/19882 are bound. If start fails because a port is busy, the existing process was left alone.

## 4. Start a session, then pin the watchdog

Load the observer token from the EnvironmentFile without printing it into shell history if possible:

```sh
set -a
source /home/patrick/.config/templu-qa/daemon.env
set +a
curl -sS -X POST http://127.0.0.1:19882/observer/new_session \
  -H "Authorization: Bearer ${TEMPLU_OBSERVER_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"lore_background":"Begin","width":1280,"height":800}'
```

Copy the returned `run_id` into `TEMPLU_QA_RUN_ID` in `daemon.env` (mode 600), then:

```sh
systemctl --user enable --now templu-qa-watchdog.service
systemctl --user status templu-qa-watchdog.service --no-pager
```

The watchdog reads `TEMPLU_QA_RUN_ID` from the EnvironmentFile and refuses to start without `--run-id` or `--run-dir`. It does not pick the newest unrelated run directory.

Manual equivalent:

```sh
/usr/bin/python3 -m tools.qa_harness.watchdog \
  --runs-dir /home/patrick/.cache/templu-runs \
  --run-id "$TEMPLU_QA_RUN_ID" \
  --observer-url http://127.0.0.1:19882 \
  --ticket-dir /home/patrick/.cache/templu-runs/watchdog
```

## 5. Player process

The Runtime Player receives only `TEMPLU_PLAYER_TOKEN` and talks to `http://127.0.0.1:19881`.
It must not receive `TEMPLU_OBSERVER_TOKEN`. Ordinary locomotion uses `/player/motor` with a landmark box and steering keys.

## 6. Stop without touching unrelated Chrome

```sh
systemctl --user stop templu-qa-watchdog.service templu-qa-daemon.service
```

Do not `pkill chrome`. Stop only the QA daemon/watchdog units.
