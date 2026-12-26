using System.Collections;
using UnityEngine;

namespace PencilMarks
{
    /// <summary>
    /// Grey-box of scenes 1, 2 and 4 of ../../../script.md. Lines appear as subtitles.
    /// Drop a recording at Resources/PencilMarks/Voice/&lt;id&gt; (for example s1_03) and it plays instead of silence.
    ///
    /// Editor keys (click the Game view first): 1, 2, 4 jump to a scene, Space skips a pause,
    /// R recentres, drag the mouse to look around.
    /// </summary>
    public class GreyBoxFilm : MonoBehaviour
    {
        [Tooltip("Set by the Pencil Marks menu, so the shader is included in builds.")]
        public Material baseMaterial;

        ViewerRig rig;
        GreyRoom room;
        AudioSource effects, ambience, voice;
        Transform sceneRoot;
        bool skip;
        int lineNumber;
        string scenePrefix = "s1";

        static readonly Vector3 FrameAt = new Vector3(GreyRoom.FrameX, 1.1f, GreyRoom.FrameFaceZ);

        IEnumerator Start()
        {
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            rig = ViewerRig.Create(font);
            room = new GreyRoom(baseMaterial, font);
            effects = rig.Cam.gameObject.AddComponent<AudioSource>();
            ambience = rig.Cam.gameObject.AddComponent<AudioSource>();
            ambience.loop = true;
            voice = rig.Cam.gameObject.AddComponent<AudioSource>();
            rig.Black(true);

            // Give a headset a moment to start tracking before the first recentre.
            float waited = 0;
            while (!ViewerRig.HeadsetPresent && waited < 3f)
            {
                waited += Time.deltaTime;
                yield return null;
            }
            yield return new WaitForSeconds(1f);
            yield return Film(1);
        }

        IEnumerator Film(int from)
        {
            if (from <= 1) yield return SceneOne();
            if (from <= 2) yield return SceneTwo();
            yield return SceneFour();
            Black();
            var path = rig.SaveGazeLog();
            Debug.Log("Gaze log saved to " + path);
            rig.Subtitle("End of the grey-box test.");
        }

        void OnGUI()
        {
            var e = Event.current;
            if (rig == null) return;
            if (e.type == EventType.MouseDrag) rig.Look(e.delta);
            if (e.type != EventType.KeyDown) return;
            if (e.keyCode == KeyCode.Space) skip = true;
            else if (e.keyCode == KeyCode.R) rig.Recentre();
            else if (e.keyCode == KeyCode.Alpha1) Jump(1);
            else if (e.keyCode == KeyCode.Alpha2) Jump(2);
            else if (e.keyCode == KeyCode.Alpha4) Jump(4);
        }

        void Jump(int scene)
        {
            StopAllCoroutines();
            effects.Stop();
            voice.Stop();
            ambience.Stop();
            rig.Subtitle("");
            StartCoroutine(Film(scene));
        }

        // ---------- helpers ----------

        IEnumerator Wait(float seconds)
        {
            skip = false;
            for (float t = 0; t < seconds && !skip; t += Time.deltaTime) yield return null;
        }

        IEnumerator Say(string who, string text, float after = 0.8f)
        {
            var id = scenePrefix + "_" + (++lineNumber).ToString("00");
            var clip = Resources.Load<AudioClip>("PencilMarks/Voice/" + id);
            float length = 1.2f + text.Length * 0.06f;
            if (clip)
            {
                voice.clip = clip;
                voice.Play();
                length = clip.length;
            }
            rig.Subtitle(who + ":  " + Wrap(text));
            yield return Wait(length);
            voice.Stop();
            rig.Subtitle("");
            yield return Wait(after);
        }

        static string Wrap(string text)
        {
            var result = new System.Text.StringBuilder();
            int width = 0;
            foreach (var word in text.Split(' '))
            {
                if (width + word.Length > 34) { result.Append('\n'); width = 0; }
                else if (width > 0) { result.Append(' '); width++; }
                result.Append(word);
                width += word.Length;
            }
            return result.ToString();
        }

        void Play(AudioClip clip) => effects.PlayOneShot(clip);
        void Black() => rig.Black(true);
        void Show() => rig.Black(false);

        void NewScene(string name, string prefix)
        {
            Black();
            if (sceneRoot) Destroy(sceneRoot.gameObject);
            sceneRoot = room.Group(name);
            rig.SceneName = name;
            rig.ClearInterests();
            rig.SetInterest("doorframe", FrameAt);
            scenePrefix = prefix;
            lineNumber = 0;
        }

        /// <summary>Move something in a straight line, easing at both ends.</summary>
        IEnumerator Move(Transform what, Vector3 to, float seconds)
        {
            var from = what.localPosition;
            for (float t = 0; t < seconds; t += Time.deltaTime)
            {
                if (!what) yield break;
                what.localPosition = Vector3.Lerp(from, to, Mathf.SmoothStep(0, 1, t / seconds));
                yield return null;
            }
            if (what) what.localPosition = to;
        }

        /// <summary>The measuring ritual: black, a tap, the pencil, and the new line.</summary>
        IEnumerator Tap()
        {
            Play(TempSounds.Tap());
            yield return Wait(0.7f);
            Play(TempSounds.Pencil());
            yield return Wait(1.4f);
        }

        // ---------- Scene 1: under the table, age 4 ----------

        IEnumerator SceneOne()
        {
            NewScene("age4", "s1");
            room.Mood(new Color(0.45f, 0.4f, 0.32f), 0.9f, 0.3f, 0);
            rig.SetView(new Vector3(0, 0.55f, 0.1f), 0);

            var mom = room.Feet("Mom feet", GreyRoom.MomColor, sceneRoot);
            mom.localPosition = new Vector3(-1.2f, 0, 1.7f);
            var dad = room.Feet("Dad feet", GreyRoom.DadColor, sceneRoot);
            dad.localPosition = new Vector3(2.6f, 0, 0.55f);
            var rabbit = room.Group("Rabbit", sceneRoot);
            rabbit.localPosition = new Vector3(0, 0.25f, 0.42f);
            room.Ball("Body", Vector3.zero, 0.12f, new Color(0.85f, 0.8f, 0.75f), rabbit);
            room.Ball("Head", new Vector3(0, 0.09f, 0), 0.08f, new Color(0.85f, 0.8f, 0.75f), rabbit);
            room.Hand("Child hand L", new Vector3(-0.09f, 0.22f, 0.38f), 0.05f, sceneRoot);
            room.Hand("Child hand R", new Vector3(0.09f, 0.22f, 0.38f), 0.05f, sceneRoot);
            var sunSquare = room.Box("Sun square", new Vector3(0.7f, 0.002f, 1.2f), new Vector3(0.6f, 0.002f, 0.5f), new Color(1, 0.9f, 0.55f), sceneRoot);
            rig.SetInterest("mom", new Vector3(-1.2f, 0.2f, 1.7f));

            yield return Wait(2);
            Show();
            Play(TempSounds.Tune());
            yield return Wait(12);
            yield return Say("MOM", "Peanut. If you are under there with that syrup again...", 2);
            yield return Say("MOM", "She is under there.", 3);

            Play(TempSounds.Slam());
            rig.SetInterest("dad", new Vector3(1.0f, 0.2f, 0.9f));
            yield return Move(dad, new Vector3(1.0f, 0, 0.9f), 3);
            yield return Say("DAD", "Strange. Very strange. I had one daughter when I left.", 1);
            yield return Move(dad, new Vector3(-1.5f, 0, 1.0f), 5);
            yield return Move(dad, new Vector3(0.6f, 0, 1.1f), 4);
            yield return Say("DAD", "A little peanut. About so high. Ate the last pancake. Have you seen such a person?", 1);
            yield return Say("MOM", "Don't ask me. I only work here.", 4);

            var hand = room.Hand("Dad hand", new Vector3(0.55f, 0.75f, 1.2f), 0.14f, sceneRoot);
            hand.localRotation = Quaternion.Euler(0, 200, 0);
            yield return Move(hand, new Vector3(0.18f, 0.38f, 0.55f), 3);
            yield return Say("DAD", "Come. Today is a big day.", 4);

            Black();
            yield return Wait(3);
            sunSquare.gameObject.SetActive(false);
            dad.gameObject.SetActive(false);
            hand.gameObject.SetActive(false);

            // Standing, back against the frame, looking into the room.
            rig.SetView(new Vector3(GreyRoom.FrameX, 0.91f, 2.36f), 180);
            var crouched = room.Person("Dad crouched", 1.15f, GreyRoom.DadColor, sceneRoot);
            crouched.localPosition = new Vector3(GreyRoom.FrameX + 0.05f, 0, 1.75f);
            crouched.localRotation = Quaternion.Euler(0, 180, 0);
            var book = room.Box("Composition book", new Vector3(GreyRoom.FrameX, 1.3f, 2.12f), new Vector3(0.22f, 0.02f, 0.28f), GreyRoom.Dark, sceneRoot);
            Show();
            yield return Say("DAD", "Stand straight. Heels to the wall. Chin down. No cheating.", 1);
            yield return Move(book, new Vector3(GreyRoom.FrameX, 1.03f, 2.38f), 2);
            yield return Tap();
            yield return Say("DAD", "There.", 0.5f);

            Black();
            yield return Wait(0.5f);
            crouched.gameObject.SetActive(false);
            book.gameObject.SetActive(false);
            room.Mark("PEANUT, 4", 1.02f, sceneRoot);
            rig.SetView(new Vector3(GreyRoom.FrameX + 0.1f, 0.91f, 1.85f), 0);
            Show();
            yield return Wait(3);
            yield return Say("DAD", "Look how much of you there is.", 2);
            Play(TempSounds.Tune());
            yield return Wait(8);
            Black();
            yield return Wait(3);
        }

        // ---------- Scene 2: the deer, age 7 ----------

        IEnumerator SceneTwo()
        {
            NewScene("age7", "s2");
            room.Mood(new Color(0.18f, 0.18f, 0.24f), 0.1f, 1.6f, 0);
            rig.SetView(new Vector3(0.05f, 1.10f, -0.55f), 0);
            room.Mark("PEANUT, 4", 1.02f, sceneRoot);

            var dad = room.Person("Dad sitting", 1.35f, GreyRoom.DadColor, sceneRoot);
            dad.localPosition = new Vector3(0.95f, 0, 0.35f);
            dad.localRotation = Quaternion.Euler(0, 90, 0);
            room.Box("Spelling tests", new Vector3(0.5f, 0.77f, 0.3f), new Vector3(0.22f, 0.04f, 0.3f), Color.white, sceneRoot);
            var mom = room.Person("Mom", 1.65f, GreyRoom.MomColor, sceneRoot);
            mom.localPosition = new Vector3(-1.45f, 0, 1.75f);
            rig.SetInterest("dad", new Vector3(0.95f, 1.1f, 0.35f));
            rig.SetInterest("mom", new Vector3(-1.45f, 1.2f, 1.75f));

            ambience.clip = TempSounds.Rain();
            ambience.Play();
            yield return Wait(3);
            Show();
            yield return Wait(8);
            yield return Say("MOM", "Eat before the lights go.", 0.3f);
            yield return Say("DAD", "The lights will not go. I have spoken to them.", 2);

            room.Mood(new Color(0.03f, 0.03f, 0.05f), 0, 0, 0);
            yield return Wait(2);
            yield return Say("MOM", "You spoke very nicely.", 2);

            var candle = room.Group("Candle", sceneRoot);
            room.Shape(PrimitiveType.Cylinder, "Bottle", new Vector3(0.45f, 0.83f, 0.45f), new Vector3(0.07f, 0.16f, 0.07f), new Color(0.2f, 0.4f, 0.25f), candle);
            room.Ball("Flame", new Vector3(0.45f, 0.94f, 0.45f), 0.03f, new Color(1, 0.8f, 0.3f), candle);
            room.Mood(new Color(0.07f, 0.06f, 0.07f), 0, 0, 2.2f);
            yield return Wait(4);
            Play(TempSounds.Thunder());
            yield return Wait(3);
            yield return Say("DAD", "That is only the angels bowling.", 2);
            Play(TempSounds.Thunder());
            yield return Wait(3);
            yield return Say("DAD", "That was a strike.", 4);

            // Shadow animals: flat dark shapes on the blank wall right of the doorframe.
            var deer = Deer("Dad deer", 1.0f);
            var deerHome = new Vector3(1.25f, 1.55f, 2.54f);
            deer.localPosition = deerHome;
            rig.SetInterest("shadows", deerHome);
            yield return Wait(3);
            yield return Say("DAD", "Excuse me. Is this the house where a girl is frightened of bowling?", 3);

            // The deer turns into a bird, crosses the frame and climbs to the ceiling.
            deer.gameObject.SetActive(false);
            var bird = Bird();
            bird.localPosition = deerHome;
            var path = new[]
            {
                new Vector3(0.2f, 1.75f, 2.44f), new Vector3(-0.9f, 2.1f, 2.5f),
                new Vector3(-0.3f, 2.55f, 1.6f), new Vector3(0.6f, 2.55f, 1.0f),
                new Vector3(0.9f, 2.0f, 2.52f)
            };
            var wings = new[] { bird.Find("Wing L"), bird.Find("Wing R") };
            foreach (var point in path)
            {
                var from = bird.localPosition;
                for (float t = 0; t < 2.2f; t += Time.deltaTime)
                {
                    bird.localPosition = Vector3.Lerp(from, point, t / 2.2f);
                    float flap = Mathf.Sin(Time.time * 7) * 25;
                    wings[0].localRotation = Quaternion.Euler(0, 0, -20 - flap);
                    wings[1].localRotation = Quaternion.Euler(0, 0, 20 + flap);
                    rig.SetInterest("shadows", bird.position);
                    yield return null;
                }
            }

            yield return Say("DAD", "Now you.", 1);
            var handL = room.Hand("Child hand L", new Vector3(-0.08f, 0.82f, -0.2f), 0.055f, sceneRoot);
            var handR = room.Hand("Child hand R", new Vector3(0.14f, 0.82f, -0.2f), 0.055f, sceneRoot);
            StartCoroutine(Move(handL, new Vector3(-0.08f, 1.0f, -0.12f), 2));
            yield return Move(handR, new Vector3(0.14f, 1.0f, -0.12f), 2);
            var lump = room.Shape(PrimitiveType.Sphere, "Potato", new Vector3(1.75f, 1.25f, 2.54f), new Vector3(0.34f, 0.24f, 0.01f), GreyRoom.Dark, sceneRoot);
            yield return Wait(2);
            yield return Say("DAD", "Very good. A potato.", 0.5f);
            yield return Say("MOM", "It is a better potato than your deer.", 3);

            lump.gameObject.SetActive(false);
            bird.gameObject.SetActive(false);
            var yours = Deer("Your deer", 0.6f);
            yours.localPosition = new Vector3(1.8f, 1.25f, 2.54f);
            yours.localScale = new Vector3(-0.6f, 0.6f, 1); // mirrored, so the two face each other
            deer.gameObject.SetActive(true);
            deer.localPosition = new Vector3(0.95f, 1.55f, 2.54f);
            rig.SetInterest("shadows", new Vector3(1.4f, 1.45f, 2.54f));
            yield return Wait(14); // the image the film is selling: hold it, no words

            var headDown = Quaternion.Euler(0, 0, -22);
            for (float t = 0; t < 2.5f; t += Time.deltaTime)
            {
                deer.localRotation = Quaternion.Slerp(Quaternion.identity, headDown, t / 2.5f);
                yield return null;
            }
            yield return Wait(5);

            room.Mood(new Color(0.3f, 0.3f, 0.32f), 0.1f, 2.0f, 0);
            candle.gameObject.SetActive(false);
            deer.gameObject.SetActive(false);
            yours.gameObject.SetActive(false);
            handL.gameObject.SetActive(false);
            handR.gameObject.SetActive(false);
            yield return Wait(4);
            yield return Say("DAD", "Come. While I remember.", 1);

            Black();
            ambience.Stop();
            yield return Tap();
            yield return Say("DAD", "Heels to the wall. You are on your toes.", 0.3f);
            yield return Say("MOM", "Let her be tall for one minute.", 3);
        }

        Transform Deer(string name, float scale)
        {
            var g = room.Group(name, sceneRoot);
            g.localScale = new Vector3(scale, scale, 1);
            var dark = GreyRoom.Dark;
            room.Shape(PrimitiveType.Sphere, "Head", Vector3.zero, new Vector3(0.42f, 0.3f, 0.01f), dark, g);
            room.Shape(PrimitiveType.Sphere, "Muzzle", new Vector3(0.24f, -0.06f, 0), new Vector3(0.34f, 0.16f, 0.01f), dark, g);
            room.Box("Ear", new Vector3(-0.1f, 0.24f, 0), new Vector3(0.07f, 0.32f, 0.008f), dark, g).localRotation = Quaternion.Euler(0, 0, 18);
            room.Box("Ear", new Vector3(0.08f, 0.23f, 0), new Vector3(0.06f, 0.28f, 0.008f), dark, g).localRotation = Quaternion.Euler(0, 0, -20);
            room.Box("Arm", new Vector3(-0.18f, -0.4f, 0), new Vector3(0.16f, 0.6f, 0.008f), dark, g).localRotation = Quaternion.Euler(0, 0, -12);
            room.Ball("Eye", new Vector3(0.04f, 0.03f, -0.008f), 0.035f, new Color(1, 0.75f, 0.4f), g);
            return g;
        }

        Transform Bird()
        {
            var g = room.Group("Bird", sceneRoot);
            room.Shape(PrimitiveType.Sphere, "Body", Vector3.zero, new Vector3(0.28f, 0.14f, 0.01f), GreyRoom.Dark, g);
            foreach (var side in new[] { -1, 1 })
            {
                var pivot = room.Group(side < 0 ? "Wing L" : "Wing R", g);
                room.Box("Feathers", new Vector3(side * 0.28f, 0, 0), new Vector3(0.5f, 0.13f, 0.008f), GreyRoom.Dark, pivot);
            }
            return g;
        }

        // ---------- Scene 4: sixteen ----------

        IEnumerator SceneFour()
        {
            NewScene("age16", "s4");
            room.Mood(new Color(0.55f, 0.5f, 0.4f), 1.2f, 0, 0);
            rig.SetView(new Vector3(0.1f, 1.51f, -0.4f), 0);
            room.Mark("PEANUT, 4", 1.02f, sceneRoot);
            room.Mark("PEANUT, 7", 1.21f, sceneRoot);
            room.Mark("PEANUT, 11", 1.44f, sceneRoot);

            var dad = room.Person("Dad", 1.68f, GreyRoom.DadColor, sceneRoot);
            dad.localPosition = new Vector3(1.6f, -0.35f, 1.6f); // sitting by the window
            dad.localRotation = Quaternion.Euler(0, -90, 0);
            var paper = room.Box("Newspaper", new Vector3(1.85f, 0.85f, 1.6f), new Vector3(0.02f, 0.35f, 0.5f), Color.white, sceneRoot);
            var mom = room.Person("Mom", 1.65f, GreyRoom.MomColor, sceneRoot);
            mom.localPosition = new Vector3(-1.45f, 0, 1.75f);
            var sandwich = room.Box("Sandwich", new Vector3(-1.2f, 1.1f, 1.5f), new Vector3(0.14f, 0.08f, 0.14f), Color.white, sceneRoot);
            var jessie = room.Box("Jessie's car", new Vector3(3.6f, 0.8f, 2.0f), new Vector3(1.2f, 0.9f, 1.8f), new Color(0.6f, 0.2f, 0.2f), sceneRoot);
            var handR = room.Hand("Your hand", new Vector3(0.3f, 0.82f, 0.0f), 0.08f, sceneRoot);
            rig.SetInterest("dad", new Vector3(1.6f, 1.0f, 1.6f));
            rig.SetInterest("mom", new Vector3(-1.45f, 1.3f, 1.75f));
            rig.SetInterest("window", new Vector3(2.2f, 1.45f, 1.6f));

            yield return Wait(3);
            Show();
            Play(TempSounds.Horn());
            yield return Wait(8);
            yield return Say("MOM", "Your sandwich.", 0.3f);
            yield return Move(sandwich, new Vector3(-0.55f, 1.15f, 0.6f), 2);
            yield return Wait(1.5f);
            yield return Move(sandwich, new Vector3(0.15f, 0.79f, 0.05f), 1.2f);
            yield return Wait(8);
            yield return Say("DAD", "One minute. It is your birthday month.", 1);

            paper.gameObject.SetActive(false);
            yield return Move(dad, new Vector3(1.6f, 0, 1.6f), 2);
            dad.localRotation = Quaternion.identity;
            yield return Move(dad, new Vector3(0.05f, 0, 2.2f), 5);
            rig.SetInterest("dad", new Vector3(0.05f, 1.5f, 2.2f));
            yield return Say("DAD", "Heels to the wall.", 0.5f);
            Play(TempSounds.Horn());
            yield return Say("JESSIE", "Is he measuring you?", 3);
            yield return Say("DAD", "Two seconds only.", 5); // the view does not move

            var book = room.Box("Composition book", new Vector3(0.25f, 1.25f, 2.0f), new Vector3(0.22f, 0.28f, 0.02f), GreyRoom.Dark, sceneRoot);
            yield return Say("DAD", "Stand straight. Chin down. No cheat...", 0);
            yield return Say("PEANUT", "Dad. I'm not a baby. Stop it.", 4);
            yield return Move(book, new Vector3(0.25f, 0.85f, 2.05f), 3);
            yield return Say("DAD", "Yes. Yes, of course. Go. She is waiting.", 1.5f);

            Black();
            Play(TempSounds.Slam());
            yield return Wait(3);

            // Outside the back door, which has swung open a few centimetres.
            book.gameObject.SetActive(false);
            sandwich.gameObject.SetActive(false);
            handR.gameObject.SetActive(false);
            mom.gameObject.SetActive(false);
            jessie.gameObject.SetActive(false);
            room.Box("Door leaf", new Vector3(2.25f, 1.05f, 0.43f), new Vector3(0.05f, 2.1f, 0.66f), GreyRoom.Wood, sceneRoot);
            var rest = room.Box("Door edge", new Vector3(2.25f, 1.05f, 0.98f), new Vector3(0.05f, 2.1f, 0.04f), GreyRoom.Wood, sceneRoot);
            room.Box("Outside wall L", new Vector3(2.3f, 1.3f, -0.9f), new Vector3(0.02f, 2.6f, 2.0f), GreyRoom.Dark, sceneRoot);
            dad.localPosition = new Vector3(GreyRoom.FrameX + 0.4f, 0, 2.0f);
            dad.localRotation = Quaternion.Euler(0, 180, 0); // his back to the door side of the room
            rig.SetInterest("dad", new Vector3(GreyRoom.FrameX + 0.4f, 1.3f, 2.0f));
            rig.SetView(new Vector3(2.85f, 1.51f, 0.56f), -68);
            Show();
            yield return Wait(12);

            // The wind shuts the door.
            var shut = room.Box("Door shut", new Vector3(2.27f, 1.05f, 0.55f), new Vector3(0.04f, 2.1f, 0.92f), GreyRoom.Wood, sceneRoot);
            rest.gameObject.SetActive(false);
            Play(TempSounds.Slam());
            yield return Wait(1.2f);
            Black();
            shut.gameObject.SetActive(false);
            yield return Wait(2);
            Play(TempSounds.Clink());
            yield return Wait(2);
            Play(TempSounds.Pencil());
            yield return Wait(6);
        }
    }
}
