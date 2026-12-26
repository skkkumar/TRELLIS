using System.Collections.Generic;
using UnityEngine;

namespace PencilMarks
{
    /// <summary>
    /// The kitchen, built from plain shapes at real size (1 unit = 1 metre).
    /// +Z is 12 o'clock, +X is the viewer's right.
    /// </summary>
    public class GreyRoom
    {
        public readonly Transform Root;
        public readonly Font Font;
        readonly Material baseMaterial;
        readonly Dictionary<Color, Material> materials = new Dictionary<Color, Material>();

        public static readonly Color Wall = new Color(0.78f, 0.72f, 0.62f);
        public static readonly Color Floor = new Color(0.72f, 0.6f, 0.3f);
        public static readonly Color Wood = new Color(0.45f, 0.3f, 0.18f);
        public static readonly Color Paint = new Color(0.82f, 0.78f, 0.66f);
        public static readonly Color DadColor = new Color(0.25f, 0.35f, 0.5f);
        public static readonly Color MomColor = new Color(0.3f, 0.5f, 0.35f);
        public static readonly Color Skin = new Color(0.75f, 0.58f, 0.46f);
        public static readonly Color Dark = new Color(0.06f, 0.05f, 0.04f);

        public const float FrameX = -0.45f;
        public const float FrameFaceZ = 2.49f;

        public Light Sun, Lamp, Candle;
        readonly Material textMaterial;

        public GreyRoom(Material material, Font font)
        {
            baseMaterial = material;
            Font = font;
            textMaterial = new Material(Resources.Load<Shader>("PencilText"));
            textMaterial.mainTexture = font.material.mainTexture;
            // A dynamic font can replace its atlas as new letters are needed.
            UnityEngine.Font.textureRebuilt += rebuilt =>
            {
                if (rebuilt == font) textMaterial.mainTexture = font.material.mainTexture;
            };
            Root = new GameObject("Kitchen").transform;
            Build();
        }

        public Material Mat(Color c)
        {
            if (!materials.TryGetValue(c, out var m))
            {
                m = new Material(baseMaterial) { color = c };
                if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", 0.05f);
                materials[c] = m;
            }
            return m;
        }

        public Transform Group(string name, Transform parent = null)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent ? parent : Root, false);
            return t;
        }

        public Transform Shape(PrimitiveType type, string name, Vector3 pos, Vector3 size, Color c, Transform parent = null)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent ? parent : Root, false);
            go.transform.localPosition = pos;
            // Unity's cylinder and capsule are 2 units tall.
            if (type == PrimitiveType.Cylinder || type == PrimitiveType.Capsule) size.y *= 0.5f;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = Mat(c);
            return go.transform;
        }

        public Transform Box(string name, Vector3 pos, Vector3 size, Color c, Transform parent = null)
            => Shape(PrimitiveType.Cube, name, pos, size, c, parent);

        public Transform Ball(string name, Vector3 pos, float diameter, Color c, Transform parent = null)
            => Shape(PrimitiveType.Sphere, name, pos, Vector3.one * diameter, c, parent);

        public TextMesh Label(string text, Vector3 pos, float height, Color c, Transform parent = null)
        {
            var go = new GameObject("Label");
            go.transform.SetParent(parent ? parent : Root, false);
            go.transform.localPosition = pos;
            var t = go.AddComponent<TextMesh>();
            t.font = Font;
            go.GetComponent<MeshRenderer>().sharedMaterial = textMaterial;
            t.text = text;
            t.fontSize = 64;
            t.characterSize = height * 10f / 64f;
            t.anchor = TextAnchor.MiddleLeft;
            t.color = c;
            return t;
        }

        /// <summary>A pencil mark on the left post of the doorframe.</summary>
        public Transform Mark(string text, float height, Transform parent, bool faint = false)
        {
            var g = Group("Mark " + text, parent);
            var ink = faint ? new Color(0.45f, 0.42f, 0.36f) : Dark;
            Box("Line", new Vector3(FrameX, height, FrameFaceZ - 0.003f), new Vector3(0.12f, faint ? 0.002f : 0.004f, 0.004f), ink, g);
            Label(text, new Vector3(FrameX - 0.06f, height + 0.022f, FrameFaceZ - 0.008f), faint ? 0.018f : 0.025f, ink, g);
            return g;
        }

        /// <summary>A faceless stand-in adult, facing -Z, standing at the origin of its group.</summary>
        public Transform Person(string name, float height, Color clothes, Transform parent)
        {
            var g = Group(name, parent);
            float legs = height * 0.47f, torso = height * 0.34f, head = height * 0.13f;
            Box("Leg L", new Vector3(-0.09f, legs / 2, 0), new Vector3(0.12f, legs, 0.14f), clothes * 0.7f, g);
            Box("Leg R", new Vector3(0.09f, legs / 2, 0), new Vector3(0.12f, legs, 0.14f), clothes * 0.7f, g);
            Box("Torso", new Vector3(0, legs + torso / 2, 0), new Vector3(0.38f, torso, 0.22f), clothes, g);
            Box("Arm L", new Vector3(-0.25f, legs + torso * 0.55f, 0), new Vector3(0.09f, torso, 0.1f), clothes, g);
            Box("Arm R", new Vector3(0.25f, legs + torso * 0.55f, 0), new Vector3(0.09f, torso, 0.1f), clothes, g);
            Ball("Head", new Vector3(0, height - head / 2, 0), head, Skin * 0.8f, g);
            return g;
        }

        public Transform Feet(string name, Color c, Transform parent)
        {
            var g = Group(name, parent);
            Box("Foot L", new Vector3(-0.1f, 0.04f, 0), new Vector3(0.1f, 0.07f, 0.26f), c, g);
            Box("Foot R", new Vector3(0.1f, 0.04f, 0), new Vector3(0.1f, 0.07f, 0.26f), c, g);
            Box("Shin L", new Vector3(-0.1f, 0.3f, 0.06f), new Vector3(0.09f, 0.45f, 0.09f), c * 0.8f, g);
            Box("Shin R", new Vector3(0.1f, 0.3f, 0.06f), new Vector3(0.09f, 0.45f, 0.09f), c * 0.8f, g);
            return g;
        }

        public Transform Hand(string name, Vector3 pos, float size, Transform parent)
        {
            var g = Group(name, parent);
            g.localPosition = pos;
            Box("Palm", Vector3.zero, new Vector3(size, size * 0.3f, size), Skin, g);
            for (int i = 0; i < 4; i++)
                Box("Finger", new Vector3((i - 1.5f) * size * 0.26f, 0, size * 0.75f),
                    new Vector3(size * 0.2f, size * 0.22f, size * 0.6f), Skin, g);
            return g;
        }

        Light NewLight(string name, LightType type, Vector3 pos, Color c, float intensity, float range)
        {
            var go = new GameObject(name);
            go.transform.SetParent(Root, false);
            go.transform.localPosition = pos;
            var l = go.AddComponent<Light>();
            l.type = type;
            l.color = c;
            l.intensity = intensity;
            l.range = range;
            l.shadows = LightShadows.None;
            return l;
        }

        void Build()
        {
            Box("Floor", new Vector3(0, -0.05f, 0.5f), new Vector3(4.6f, 0.1f, 4.4f), Floor);
            Box("Ceiling", new Vector3(0, 2.65f, 0.5f), new Vector3(4.6f, 0.1f, 4.4f), Paint);
            Box("Wall back", new Vector3(0, 1.3f, -1.7f), new Vector3(4.6f, 2.6f, 0.1f), Wall);
            Box("Wall left", new Vector3(-2.25f, 1.3f, 0.5f), new Vector3(0.1f, 2.6f, 4.4f), Wall);

            // Front wall with the pantry doorway.
            Box("Wall front L", new Vector3(-1.39f, 1.3f, 2.6f), new Vector3(1.74f, 2.6f, 0.1f), Wall);
            Box("Wall front R", new Vector3(1.39f, 1.3f, 2.6f), new Vector3(1.74f, 2.6f, 0.1f), Wall);
            Box("Wall above frame", new Vector3(0, 2.4f, 2.6f), new Vector3(1.04f, 0.4f, 0.1f), Wall);
            Box("Pantry", new Vector3(0, 1.1f, 3.0f), new Vector3(1.1f, 2.2f, 0.1f), Dark);
            Box("Frame left", new Vector3(FrameX, 1.1f, 2.54f), new Vector3(0.14f, 2.2f, 0.1f), Paint);
            Box("Frame right", new Vector3(-FrameX, 1.1f, 2.54f), new Vector3(0.14f, 2.2f, 0.1f), Paint);
            Box("Frame top", new Vector3(0, 2.2f, 2.54f), new Vector3(1.04f, 0.1f, 0.1f), Paint);

            // Right wall, leaving the back door open between z = 0.1 and z = 1.0.
            Box("Wall right A", new Vector3(2.25f, 1.3f, -0.8f), new Vector3(0.1f, 2.6f, 1.8f), Wall);
            Box("Wall right B", new Vector3(2.25f, 1.3f, 1.85f), new Vector3(0.1f, 2.6f, 1.7f), Wall);
            Box("Wall above door", new Vector3(2.25f, 2.35f, 0.55f), new Vector3(0.1f, 0.5f, 0.9f), Wall);
            Box("Window sky", new Vector3(2.19f, 1.45f, 1.6f), new Vector3(0.02f, 0.8f, 0.8f), new Color(0.75f, 0.85f, 0.95f));
            Box("Window bar", new Vector3(2.17f, 1.45f, 1.6f), new Vector3(0.02f, 0.04f, 0.8f), Paint);
            Box("Window post", new Vector3(2.17f, 1.45f, 1.6f), new Vector3(0.02f, 0.8f, 0.04f), Paint);

            // Table: top surface at 0.75 m.
            Box("Table top", new Vector3(0, 0.73f, 0.2f), new Vector3(1.4f, 0.04f, 0.9f), Wood);
            foreach (var x in new[] { -0.64f, 0.64f })
                foreach (var z in new[] { -0.19f, 0.59f })
                    Box("Table leg", new Vector3(x, 0.355f, z), new Vector3(0.07f, 0.71f, 0.07f), Wood);

            // Hutch with radio and coffee can (about 1.35 m up).
            Box("Hutch", new Vector3(-2.0f, 0.65f, 0.9f), new Vector3(0.4f, 1.3f, 0.9f), Wood);
            Box("Radio", new Vector3(-1.98f, 1.41f, 0.7f), new Vector3(0.18f, 0.2f, 0.34f), Dark);
            Shape(PrimitiveType.Cylinder, "Coffee can", new Vector3(-1.98f, 1.38f, 1.15f), new Vector3(0.13f, 0.16f, 0.13f), new Color(0.65f, 0.15f, 0.1f));

            // Cooking corner at 10 o'clock.
            Box("Stove", new Vector3(-1.45f, 0.45f, 2.25f), new Vector3(0.7f, 0.9f, 0.6f), new Color(0.9f, 0.9f, 0.88f));
            Shape(PrimitiveType.Cylinder, "Pot", new Vector3(-1.45f, 0.99f, 2.2f), new Vector3(0.25f, 0.18f, 0.25f), new Color(0.5f, 0.5f, 0.55f));

            Sun = NewLight("Sun", LightType.Directional, Vector3.zero, Color.white, 0.8f, 10);
            Sun.transform.rotation = Quaternion.Euler(45, -55, 0);
            Lamp = NewLight("Lamp", LightType.Point, new Vector3(0, 2.0f, 0.6f), new Color(1, 0.85f, 0.6f), 1.2f, 6);
            Candle = NewLight("Candle", LightType.Point, new Vector3(0.45f, 0.98f, 0.45f), new Color(1, 0.6f, 0.25f), 0, 5);
        }

        public void Mood(Color ambient, float sun, float lamp, float candle)
        {
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = ambient;
            Sun.intensity = sun;
            Lamp.intensity = lamp;
            Candle.intensity = candle;
        }
    }
}
