namespace MultiplyOrRelease
{
    /// <summary>离线烘好的 Arimo 描边字模（EM=224，白字加粗 5px，黑边外径 20.5px）。图集在 Resources/Fonts/GlyphAtlas.txt。</summary>
    public static class GlyphTable
    {
        public const int Em = 224;
        public const int Radius = 27;

        public struct G
        {
            public char Ch;
            public float Adv;
            public int MinX, MaxY, W, H;
            public float U0, V0, UW, VH;
        }

        public static readonly G[] All =
        {
            new G { Ch = '0', Adv = 124.578f, MinX = 9, MaxY = 157, W = 161, H = 213, U0 = 0.000000f, V0 = 0.000000f, UW = 0.078613f, VH = 0.208008f },
            new G { Ch = '1', Adv = 124.578f, MinX = 17, MaxY = 154, W = 151, H = 208, U0 = 0.079590f, V0 = 0.000000f, UW = 0.073730f, VH = 0.203125f },
            new G { Ch = '2', Adv = 124.578f, MinX = 11, MaxY = 157, W = 157, H = 211, U0 = 0.154297f, V0 = 0.000000f, UW = 0.076660f, VH = 0.206055f },
            new G { Ch = '3', Adv = 124.578f, MinX = 8, MaxY = 157, W = 161, H = 213, U0 = 0.231934f, V0 = 0.000000f, UW = 0.078613f, VH = 0.208008f },
            new G { Ch = '4', Adv = 124.578f, MinX = 5, MaxY = 154, W = 167, H = 208, U0 = 0.311523f, V0 = 0.000000f, UW = 0.081543f, VH = 0.203125f },
            new G { Ch = '5', Adv = 124.578f, MinX = 9, MaxY = 154, W = 160, H = 210, U0 = 0.394043f, V0 = 0.000000f, UW = 0.078125f, VH = 0.205078f },
            new G { Ch = '6', Adv = 124.578f, MinX = 11, MaxY = 157, W = 158, H = 213, U0 = 0.473145f, V0 = 0.000000f, UW = 0.077148f, VH = 0.208008f },
            new G { Ch = '7', Adv = 124.578f, MinX = 11, MaxY = 154, W = 157, H = 208, U0 = 0.551270f, V0 = 0.000000f, UW = 0.076660f, VH = 0.203125f },
            new G { Ch = '8', Adv = 124.578f, MinX = 9, MaxY = 157, W = 160, H = 213, U0 = 0.628906f, V0 = 0.000000f, UW = 0.078125f, VH = 0.208008f },
            new G { Ch = '9', Adv = 124.578f, MinX = 10, MaxY = 157, W = 158, H = 213, U0 = 0.708008f, V0 = 0.000000f, UW = 0.077148f, VH = 0.208008f },
            new G { Ch = ',', Adv = 62.234f, MinX = 20, MaxY = 24, W = 76, H = 107, U0 = 0.786133f, V0 = 0.000000f, UW = 0.037109f, VH = 0.104492f },
            new G { Ch = '.', Adv = 62.234f, MinX = 20, MaxY = 24, W = 76, H = 107, U0 = 0.824219f, V0 = 0.000000f, UW = 0.037109f, VH = 0.104492f },
            new G { Ch = 'K', Adv = 149.406f, MinX = 18, MaxY = 154, W = 183, H = 208, U0 = 0.862305f, V0 = 0.000000f, UW = 0.089355f, VH = 0.203125f },
            new G { Ch = 'M', Adv = 186.594f, MinX = 18, MaxY = 154, W = 204, H = 208, U0 = 0.000000f, V0 = 0.209961f, UW = 0.099609f, VH = 0.203125f },
            new G { Ch = 'B', Adv = 149.406f, MinX = 18, MaxY = 154, W = 174, H = 208, U0 = 0.100586f, V0 = 0.209961f, UW = 0.084961f, VH = 0.203125f },
            new G { Ch = 'T', Adv = 136.828f, MinX = 5, MaxY = 154, W = 181, H = 208, U0 = 0.186523f, V0 = 0.209961f, UW = 0.088379f, VH = 0.203125f },
            new G { Ch = 'P', Adv = 149.406f, MinX = 18, MaxY = 154, W = 174, H = 208, U0 = 0.275879f, V0 = 0.209961f, UW = 0.084961f, VH = 0.203125f },
            new G { Ch = 'E', Adv = 149.406f, MinX = 18, MaxY = 154, W = 176, H = 208, U0 = 0.361816f, V0 = 0.209961f, UW = 0.085938f, VH = 0.203125f },
            new G { Ch = '-', Adv = 74.594f, MinX = 10, MaxY = 69, W = 109, H = 72, U0 = 0.448730f, V0 = 0.209961f, UW = 0.053223f, VH = 0.070313f },
            new G { Ch = 'k', Adv = 112.000f, MinX = 15, MaxY = 163, W = 151, H = 217, U0 = 0.502930f, V0 = 0.209961f, UW = 0.073730f, VH = 0.211914f },
            new G { Ch = 'b', Adv = 124.578f, MinX = 14, MaxY = 163, W = 155, H = 219, U0 = 0.577637f, V0 = 0.209961f, UW = 0.075684f, VH = 0.213867f },
            new G { Ch = 'm', Adv = 186.594f, MinX = 15, MaxY = 121, W = 211, H = 175, U0 = 0.654297f, V0 = 0.209961f, UW = 0.103027f, VH = 0.170898f }
        };
    }
}