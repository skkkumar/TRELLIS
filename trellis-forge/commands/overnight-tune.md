---
description: Start an autoresearch-style improvement loop (TRELLIS quality, XR frame time, or training) with caps
argument-hint: "<target: trellis | frametime | train> [max trials] [max hours]"
---
Target: $ARGUMENTS

Follow the `autoresearch-loop` skill. Do the setup with me first (editable file, frozen eval, budgets, caps, branch `autoresearch/<tag>`),
confirm, run the baseline, then loop without asking until a cap is hit. Check `gpu-remote` — this must run on the GPU machine.
End with the morning report.
