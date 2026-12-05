using System;
using System.Collections.Generic;
using UnityEngine;

namespace MultiplyOrRelease
{
    /// <summary>
    /// 离线烘好的描边数字：启动时解码一次图集，之后每个字形一次 DrawTextureWithTexCoords。
    /// 描边是烘焙时按距离场膨胀出来的，跟字号无关，不会因为字号变大出现断口。
    /// </summary>
    public static class OutlinedGlyphs
    {
        static Dictionary<char, GlyphTable.G> _map;
        static Texture2D _atlas;

        public static bool Ready { get { return _atlas != null; } }

        public static void Bake()
        {
            if (_atlas != null) return;
            var ta = Resources.Load<TextAsset>("Fonts/GlyphAtlas");
            if (ta == null) return;
            var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false)
            {
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp,
                name = "outlined_glyph_atlas"
            };
            if (!tex.LoadImage(Convert.FromBase64String(ta.text))) return;
            _atlas = tex;
            _map = new Dictionary<char, GlyphTable.G>(GlyphTable.All.Length);
            for (int i = 0; i < GlyphTable.All.Length; i++)
                _map[GlyphTable.All[i].Ch] = GlyphTable.All[i];
        }

        public static bool Measure(string text, int size,
                                   out float width, out float minY, out float maxY)
        {
            width = 0f; minY = 0f; maxY = 0f;
            if (_atlas == null || string.IsNullOrEmpty(text) || size <= 0) return false;
            float s = size / (float)GlyphTable.Em;
            bool any = false;
            for (int i = 0; i < text.Length; i++)
            {
                GlyphTable.G g;
                if (!_map.TryGetValue(text[i], out g)) continue;
                float top = g.MaxY * s;
                float bot = (g.MaxY - (g.H - GlyphTable.Radius * 2)) * s;
                if (!any) { minY = bot; maxY = top; any = true; }
                else
                {
                    minY = Mathf.Min(minY, bot);
                    maxY = Mathf.Max(maxY, top);
                }
                width += g.Adv * s;
            }
            return any;
        }

        public static bool Draw(string text, int size, float centerX, float baselineY)
        {
            float w, lo, hi;
            if (!Measure(text, size, out w, out lo, out hi)) return false;
            float s = size / (float)GlyphTable.Em;
            float pen = centerX - w * 0.5f;
            int r = GlyphTable.Radius;
            var uv = new Rect();
            Color prev = GUI.color;
            GUI.color = Color.white;
            for (int i = 0; i < text.Length; i++)
            {
                GlyphTable.G g;
                if (!_map.TryGetValue(text[i], out g)) continue;
                var dst = new Rect(pen + (g.MinX - r) * s,
                                   baselineY - (g.MaxY + r) * s,
                                   g.W * s, g.H * s);
                uv.Set(g.U0, g.V0, g.UW, g.VH);
                GUI.DrawTextureWithTexCoords(dst, _atlas, uv);
                pen += g.Adv * s;
            }
            GUI.color = prev;
            return true;
        }
    }
}