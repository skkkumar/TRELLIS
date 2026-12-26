using System;
using UnityEngine;

namespace PencilMarks
{
    /// <summary>Stand-in sounds made in code, so the grey-box needs no audio files.</summary>
    public static class TempSounds
    {
        const int Rate = 22050;

        static AudioClip Make(string name, float seconds, Func<float, System.Random, float> wave)
        {
            var data = new float[(int)(seconds * Rate)];
            var random = new System.Random(name.Length * 31);
            for (int i = 0; i < data.Length; i++)
                data[i] = Mathf.Clamp(wave(i / (float)Rate, random), -1, 1);
            var clip = AudioClip.Create(name, data.Length, 1, Rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        static float Noise(System.Random r) => (float)r.NextDouble() * 2 - 1;
        static float Sine(float t, float hz) => Mathf.Sin(2 * Mathf.PI * hz * t);

        public static AudioClip Tap() => Make("tap", 0.15f, (t, r) => Sine(t, 180) * Mathf.Exp(-t * 40));

        public static AudioClip Pencil() => Make("pencil", 0.9f,
            (t, r) => Noise(r) * 0.25f * Mathf.Abs(Sine(t, 9)));

        public static AudioClip Thunder()
        {
            float low = 0;
            return Make("thunder", 3f, (t, r) =>
            {
                low = Mathf.Lerp(low, Noise(r), 0.04f);
                return low * 3f * Mathf.Exp(-t * 1.2f);
            });
        }

        public static AudioClip Slam() => Make("slam", 0.5f,
            (t, r) => (Noise(r) * 0.6f + Sine(t, 70)) * Mathf.Exp(-t * 14));

        public static AudioClip Clink() => Make("clink", 0.5f,
            (t, r) => (Sine(t, 2300) + Sine(t, 3100)) * 0.2f * Mathf.Exp(-t * 12));

        public static AudioClip Horn() => Make("horn", 0.9f,
            (t, r) => (t < 0.3f || t > 0.5f) ? (Sine(t, 390) + Sine(t, 490)) * 0.2f : 0);

        public static AudioClip Rain()
        {
            float last = 0;
            return Make("rain", 4f, (t, r) =>
            {
                float n = Noise(r);
                float high = n - last;
                last = n;
                return high * 0.06f;
            });
        }

        /// <summary>Mom's tune. A placeholder of six notes until the real one is composed.</summary>
        public static AudioClip Tune()
        {
            float[] notes = { 392, 440, 523, 440, 392, 330 };
            const float length = 0.6f;
            return Make("tune", notes.Length * length, (t, r) =>
            {
                int i = Mathf.Min((int)(t / length), notes.Length - 1);
                float local = t - i * length;
                float envelope = Mathf.Sin(Mathf.PI * Mathf.Clamp01(local / length));
                return (Sine(t, notes[i]) + 0.2f * Sine(t, notes[i] * 2)) * 0.18f * envelope;
            });
        }
    }
}
