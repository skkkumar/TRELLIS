---
name: gpu-remote
description: Use whenever a task needs the GPU (TRELLIS, SAM 3D, training, autoresearch) or a device (headset, phone, Mac), and the user may be away from the GPU PC. Explains the Finland GPU PC / India setup, how to reach it, and what must stay local.
---

# GPU machine and remote work

Setup: the GPU PC is in **Finland**; the user often works from **India**. Latency (~150–200 ms) does not matter
for batch jobs (generation, training, autoresearch); it does matter for anything interactive in VR.

## What runs where

| Work | Runs on | Why |
|---|---|---|
| TRELLIS, SAM 3D, training, autoresearch | Finland GPU PC | needs the GPU; batch, latency-insensitive |
| Code, plans, reviews, asset critique | anywhere (cloud session, laptop) | no GPU needed |
| Unity builds | Finland PC or a local laptop | either; builds are files |
| **Quest testing** | headset in India + APK | `adb install` over USB/Wi-Fi locally; APK can be built in Finland and copied |
| **PC VR testing** | a PC with GPU **next to the headset** | streaming VR across continents is unusable |
| **Vision Pro / iOS** | a Mac + device, local | Xcode signing and deploy |
| Android phone | local device | `adb` |

## Reaching the Finland PC from India

1. **Tailscale** on the PC and laptop (private network, no port forwarding). Then `ssh gpu-fi`.
2. Long jobs in `tmux` so a dropped connection doesn't kill them: `tmux new -s forge`.
3. **Claude Code on the PC**: either run Claude Code there over SSH, or enable Remote Control in the Claude
   desktop app on that PC (Settings → Claude Code → Remote Control) and share the TRELLIS folder, so cloud /
   phone sessions can run commands on it.
4. Results back: `rsync -av gpu-fi:TRELLIS/out/<name> ./out/` or Syncthing for the Generated assets folder.
   Code moves with git.

## Keeping the Finland PC reachable

- BIOS: power on after power loss. OS: never sleep; Wake-on-LAN as backup.
- A UPS if power is unreliable; a smart plug to hard-reboot if it hangs.
- Pin the NVIDIA driver/CUDA version; don't let automatic updates change it.
- Someone local who can press the power button, for the rare worst case.

## Making it portable (so it can move to India or the cloud)

- Keep model weights in a local folder (`TRELLIS_MODEL=/data/models/TRELLIS-image-large`) — no HF dependency.
- Containerise the env (CUDA base image + `setup.sh`) so the same image runs on the Finland PC, a future PC in
  India, or a rented cloud GPU in India (e.g. AWS Mumbai `ap-south-1` GPU instances, or local Indian GPU clouds).
- TRELLIS needs ≈16 GB+ VRAM; check SAM 3D's own requirement before choosing a cloud instance.

## Rule for Claude
Before running a GPU command, check `nvidia-smi` succeeds on the machine you're on. If not, you're not on the GPU
box: run it over SSH or ask the user; never pretend the run happened.
