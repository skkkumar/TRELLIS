using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.XR;

namespace PencilMarks
{
    /// <summary>
    /// Places a seated viewer at a chosen virtual eye position. Real leaning and looking are kept;
    /// the eye height is whatever the scene asks for, and it only changes while the view is black.
    /// </summary>
    public class ViewerRig : MonoBehaviour
    {
        public const int OverlayLayer = 5; // Unity's built-in "UI" layer: still drawn during black.

        public Camera Cam { get; private set; }

        Vector3 target = new Vector3(0, 1.1f, 0);
        float sceneYaw;
        Vector3 headHome;      // real head position captured at the last cut
        float headHomeYaw;     // real head yaw captured once, so "12 o'clock" is where the viewer faces
        bool yawCaptured;
        float mouseYaw, mousePitch;
        int sceneMask;

        TextMesh subtitle;
        Transform subtitleRoot;

        readonly StringBuilder gaze = new StringBuilder("seconds,scene,looking_at,yaw,pitch,height\n");
        readonly Dictionary<string, Vector3> interests = new Dictionary<string, Vector3>();
        public string SceneName = "";
        float nextSample;

        public static ViewerRig Create(Font font)
        {
            var root = new GameObject("ViewerRig");
            var rig = root.AddComponent<ViewerRig>();

            var camGo = new GameObject("Head");
            camGo.tag = "MainCamera";
            camGo.transform.SetParent(root.transform, false);
            rig.Cam = camGo.AddComponent<Camera>();
            rig.Cam.nearClipPlane = 0.05f;
            rig.Cam.farClipPlane = 60f;
            rig.Cam.clearFlags = CameraClearFlags.SolidColor;
            rig.Cam.backgroundColor = Color.black;
            camGo.AddComponent<AudioListener>();
            XRDevice.DisableAutoXRCameraTracking(rig.Cam, true); // the pose is applied below
            rig.sceneMask = ~0;

            var sub = new GameObject("Subtitle");
            sub.layer = OverlayLayer;
            rig.subtitleRoot = sub.transform;
            rig.subtitle = sub.AddComponent<TextMesh>();
            rig.subtitle.font = font;
            sub.GetComponent<MeshRenderer>().sharedMaterial = font.material;
            rig.subtitle.anchor = TextAnchor.MiddleCenter;
            rig.subtitle.alignment = TextAlignment.Center;
            rig.subtitle.fontSize = 64;
            rig.subtitle.characterSize = 0.005f;
            return rig;
        }

        static bool TryHead(out Vector3 pos, out Quaternion rot)
        {
            pos = Vector3.zero;
            rot = Quaternion.identity;
            var head = InputDevices.GetDeviceAtXRNode(XRNode.Head);
            return head.isValid
                   && head.TryGetFeatureValue(CommonUsages.devicePosition, out pos)
                   && head.TryGetFeatureValue(CommonUsages.deviceRotation, out rot);
        }

        public static bool HeadsetPresent => TryHead(out _, out _);

        /// <summary>Move to a new virtual position. Call only while black.</summary>
        public void SetView(Vector3 eyePosition, float yaw)
        {
            target = eyePosition;
            sceneYaw = yaw;
            mouseYaw = mousePitch = 0;
            if (TryHead(out var pos, out var rot))
            {
                headHome = pos;
                if (!yawCaptured) { headHomeYaw = rot.eulerAngles.y; yawCaptured = true; }
            }
            Apply();
            SnapSubtitle();
        }

        public void Recentre()
        {
            yawCaptured = false;
            SetView(target, sceneYaw);
        }

        public void Black(bool black)
        {
            Cam.cullingMask = black ? (1 << OverlayLayer) : sceneMask;
        }

        public void Subtitle(string text)
        {
            subtitle.text = text;
        }

        public void Look(Vector2 delta)
        {
            mouseYaw += delta.x * 0.2f;
            mousePitch = Mathf.Clamp(mousePitch + delta.y * 0.2f, -80, 80);
        }

        public void SetInterest(string name, Vector3 world) => interests[name] = world;
        public void ClearInterests() => interests.Clear();

        void Apply()
        {
            var rigRot = Quaternion.Euler(0, sceneYaw - headHomeYaw, 0);
            transform.SetPositionAndRotation(target - rigRot * headHome, rigRot);
            if (TryHead(out var pos, out var rot))
            {
                Cam.transform.localPosition = pos;
                Cam.transform.localRotation = rot;
            }
            else
            {
                Cam.transform.localPosition = headHome;
                Cam.transform.localRotation = Quaternion.Euler(mousePitch, mouseYaw, 0);
            }
        }

        void SnapSubtitle()
        {
            var flat = Quaternion.Euler(0, Cam.transform.eulerAngles.y, 0);
            subtitleRoot.SetPositionAndRotation(Cam.transform.position + flat * new Vector3(0, -0.32f, 1.2f), flat);
        }

        // Apply the newest head pose again just before drawing, or the headset view judders.
        void OnEnable() => Application.onBeforeRender += Apply;
        void OnDisable() => Application.onBeforeRender -= Apply;

        void LateUpdate()
        {
            Apply();

            // The subtitle trails the gaze gently, so it never feels glued to the face.
            var flat = Quaternion.Euler(0, Cam.transform.eulerAngles.y, 0);
            var goal = Cam.transform.position + flat * new Vector3(0, -0.32f, 1.2f);
            float k = 1 - Mathf.Exp(-4 * Time.deltaTime);
            subtitleRoot.position = Vector3.Lerp(subtitleRoot.position, goal, k);
            subtitleRoot.rotation = Quaternion.Slerp(subtitleRoot.rotation, flat, k);

            if (Time.time >= nextSample && SceneName.Length > 0)
            {
                nextSample = Time.time + 0.5f;
                Sample();
            }
        }

        void Sample()
        {
            string best = "elsewhere";
            float bestAngle = 20f;
            foreach (var pair in interests)
            {
                float a = Vector3.Angle(Cam.transform.forward, pair.Value - Cam.transform.position);
                if (a < bestAngle) { bestAngle = a; best = pair.Key; }
            }
            var e = Cam.transform.eulerAngles;
            gaze.AppendFormat(CultureInfo.InvariantCulture, "{0:F1},{1},{2},{3:F0},{4:F0},{5:F2}\n",
                Time.time, SceneName, best, e.y, Mathf.DeltaAngle(0, e.x), Cam.transform.position.y);
        }

        public string SaveGazeLog()
        {
            var path = Path.Combine(Application.persistentDataPath,
                "gaze-" + System.DateTime.Now.ToString("yyyyMMdd-HHmmss") + ".csv");
            File.WriteAllText(path, gaze.ToString());
            return path;
        }

        void OnApplicationPause(bool paused)
        {
            if (paused && gaze.Length > 100) SaveGazeLog();
        }
    }
}
