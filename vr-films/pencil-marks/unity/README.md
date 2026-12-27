# Pencil Marks grey-box

Scenes 1 (age 4), 2 (age 7) and 4 (age 16) of [the script](../script.md), made of plain shapes, with subtitles and stand-in sounds. The whole set is built by code when you press Play.

## Run it on your computer

1. Make a new **Unity 6** project from the **Universal 3D** template.
2. Copy `Assets/PencilMarks` from this folder into the project's `Assets`.
3. Choose **Pencil Marks > Create grey-box scene** in the menu bar.
4. Press **Play** and click the Game view. Drag to look around. `1` `2` `4` jump to a scene, `Space` skips a pause, `R` recentres.

## Run it on a Quest

1. **Edit > Project Settings > XR Plug-in Management**: install it, then tick **OpenXR** on the Android tab.
2. Under **OpenXR** (Android tab): enable the **Meta Quest** feature group and add the **Oculus Touch Controller Profile**.
3. **File > Build Profiles**: switch to Android (or Meta Quest), plug in the headset with developer mode on, then **Build And Run**.
4. Sit down and look straight ahead as it starts. That direction becomes 12 o'clock.

## What to test

Show it to a few people without explaining it, then ask:

1. Did you notice you had grown? When?
2. Was it comfortable to see from standing height while sitting?
3. What did you see on the wall during the power cut?
4. At the end of the last scene, did anything feel different about how you moved?

A gaze log (`gaze-*.csv`, what the viewer faced every half second) is written to the app's data folder when the film ends or the headset is taken off. On a Quest that is `Android/data/<your app id>/files/`.

## Not in this grey-box

Scenes 3, 5, 6 and 7, recorded voices, hand tracking, soft fades (cuts are hard) and real art. To try voices, put clips in `Assets/PencilMarks/Resources/PencilMarks/Voice/`, named by scene and line order: `s1_01`, `s1_02`, and so on.
