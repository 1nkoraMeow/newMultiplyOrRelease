using UnityEngine;

namespace MultiplyOrRelease
{
    /// <summary>
    /// 【4 家版】的阵营表 —— 四角布局。
    ///
    /// ★ 这张表最初是从第 94~99 轮那套原样搬过来的；第 110 轮把面板里调好的颜色
    ///   同步了回来（见下面 <see cref="Defs"/> 的注释）。
    ///   以后用户改 4 家版的颜色/名字，改这里；**不要**去动 <see cref="FactionSet8"/>。
    /// 顺序 = 阵营 Index：0 左上 / 1 右上 / 2 左下 / 3 右下。
    ///
    /// ★★ 第 110 轮起：改这张表**一定生效**。面板调过的颜色是临时覆盖
    ///   （`mor.set.hsv.*.4.<下标>`），但每条都记着写入时的出厂值；下次启动发现
    ///   表里的值变了，旧覆盖自动作废并删除，直接用这张表的新值。
    /// </summary>
    public static class FactionSet4
    {
        /// <summary>离最近两条边留多少比例（1.82m / 14m ≈ 0.13）。</summary>
        const float Margin = 0.13f;

        /// <summary>
        /// ★★ 随机一套 S=V=1 的正色（橙红 / 紫 / 绿 / 蓝），色相间隔 ≥ 70°；TextBlack 按亮度手配。
        /// ★ 名字那几行按「头衔 / 名字 / 称号」三段填，**缺的那段留 null，整行不画**
        /// ★ 文字黑/白是**每家手填**的（`TextBlack`），不再按颜色推算：
        /// </summary>
        public static readonly FactionDef[] Defs =
        {
            // 0 —— 左上
            new FactionDef
            {
                Hsv = new Vector3(252f, 1f, 0.92f),
                TextBlack = false,
                Label = "Color1",
                Title = null, Name = "King ra VI", Epithet = "the Legend",
                Deco = new TerritoryDeco.Style { Kind = TerritoryDeco.Kind.Hex, R = 47, Line = 2.6f, Shade = 0.80f },
                Home = FactionSet.Corner(0, Margin),
            },
            // 1 —— 右上
            new FactionDef
            {
                Hsv = new Vector3(120f, 1f, 1f),
                TextBlack = true,
                Label = "Color2",
                Title = null, Name = "Captain Axis Leserxis XI", Epithet = "the Ruinous",
                Deco = new TerritoryDeco.Style { Kind = TerritoryDeco.Kind.HexDouble, R = 20, Line = 1.3f, Shade = 0.78f },
                Home = FactionSet.Corner(1, Margin),
            },
            // 2 —— 左下
            new FactionDef
            {
                Hsv = new Vector3(174f, 1f, 1f),
                TextBlack = true,
                Label = "Color3",
                Title = null, Name = "Captain Ariel II", Epithet = "the Legend",
                Deco = new TerritoryDeco.Style { Kind = TerritoryDeco.Kind.Hex, R = 28, Line = 2.0f, Shade = 0.80f },
                Home = FactionSet.Corner(2, Margin),
            },
            // 3 —— 右下
            new FactionDef
            {
                Hsv = new Vector3(359f, 1f, 1f),
                TextBlack = true,
                Label = "Color4",
                Title = null, Name = "King Wv II", Epithet = "the Legend",
                Deco = new TerritoryDeco.Style { Kind = TerritoryDeco.Kind.Jittered, R = 45, Line = 2.2f, Shade = 0.80f },
                Home = FactionSet.Corner(3, Margin),
            },
        };
    }
}
