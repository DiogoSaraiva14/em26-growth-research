using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;
using System.Reflection;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Unity.IL2CPP;
using HarmonyLib;

namespace EM26GrowthV2
{
    // Growth V2 (draft). Patches the iamgri mod's career-arc draw so that playing time, environment, coaching,
    // determination and a new hidden Ambition stat decide whether a player gets a riser / steady / fader arc.
    // DEFAULT = SHADOW: nothing is changed, the plugin only logs what it WOULD change (compare with the offline sim).
    [BepInPlugin("local.em26.growthv2", "EM26 Growth V2", "0.3.0")]
    public class Plugin : BasePlugin
    {
        public static Plugin I; public static ConfigEntry<bool> Apply, UseTranspilers, UseArcPatch, UseProd; public static ConfigEntry<int> Stage; public static ConfigEntry<float> WPlay, WCoach, WEnv, AmbW;
        public static string StateDir;
        public override void Load()
        {
            I = this;
            Apply = Config.Bind("General", "Apply", false, "false = shadow mode (log only); true = change the arcs");
            Stage = Config.Bind("Safety", "Stage", 4, "bisect aid: 0 = nothing patched, 1 = +Step hook, 2 = +Draw hook, 3 = +Target hook, 4 = +constant rewrites");
            UseTranspilers = Config.Bind("Safety", "Transpilers", true, "patch hard-coded constants inside the mod (Own/Target/Step)");
            UseArcPatch = Config.Bind("Safety", "ArcPatch", true, "re-draw career arcs (Draw/Target/Step hooks)");
            UseProd = Config.Bind("Safety", "Productivity", true, "replace the noisy determination multiplier");
            WPlay = Config.Bind("Weights", "PlayingTime", 0.45f, "Q weight of playing time");
            WCoach = Config.Bind("Weights", "Coaching", 0.30f, "Q weight of coaching");
            WEnv = Config.Bind("Weights", "Environment", 0.25f, "Q weight of competition level");
            AmbW = Config.Bind("Weights", "AmbitionShare", 0.4f, "share of the speed term that comes from Ambition (rest = Determination)");
            StateDir = Path.Combine(Paths.BepInExRootPath, "emskin");
            Core.H = new Harmony("local.em26.growthv2");
            var ver = Path.Combine(StateDir, "version.txt"); string v = File.Exists(ver) ? File.ReadAllText(ver).Trim() : "?";
            if (!v.StartsWith("4.1.1")) { Log.LogWarning("growthv2: mod version '" + v + "' is not 4.1.1 - patches not applied (re-check the IL first)"); return; }
            string dir = Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            Shape.Load(Path.Combine(dir, "growthv2-shape-table.tsv")); Th.Load(Path.Combine(dir, "growthv2-theta.txt"));
            AppDomain.CurrentDomain.AssemblyLoad += (s, e) => { if (e.LoadedAssembly.GetName().Name == "EMSkinCore") Core.Attach(e.LoadedAssembly); };
            System.Reflection.Assembly cur = null; foreach (var a in AppDomain.CurrentDomain.GetAssemblies()) if (a.GetName().Name == "EMSkinCore") cur = a;
            if (cur != null) Core.Attach(cur); else Log.LogInfo("growthv2: core not loaded yet - waiting for it");
            Log.LogInfo("growthv2: loaded, mode = " + (Apply.Value ? "APPLY" : "SHADOW (log only)"));
        }
        public static void PatchAll(Harmony h, Type growth, Type path)
        {
            int st = Stage.Value; I.Log.LogInfo("growthv2: stage " + st);
            if (UseArcPatch.Value) { if (st >= 1) Patch(h, growth, "Step", nameof(P.StepPre), null); if (st >= 2) Patch(h, path, "Draw", null, nameof(P.DrawPost)); if (st >= 3) { Patch(h, path, "Target", nameof(P.TargetPre), null); Patch(h, growth, "PotOf", null, nameof(P.PotOfPost)); } }
            if (st >= 4) Tx.Apply(h, growth, path);
        }
        static void Patch(Harmony h, Type t, string name, string pre, string post)
        {
            var m = AccessTools.Method(t, name); if (m == null) { I.Log.LogWarning("growthv2: " + t.Name + "." + name + " not found"); return; }
            h.Patch(m, pre == null ? null : new HarmonyMethod(typeof(P).GetMethod(pre)), post == null ? null : new HarmonyMethod(typeof(P).GetMethod(post)));
        }
    }

    // Per-player context captured when the mod's weekly Step starts (Draw is called from inside Step -> Target).
    // The iamgri mod reloads its whole core (a new EMSkinCore assembly) every time a game is left, so patches must follow the newest generation.
    public static class Core
    {
        public static System.Reflection.Assembly Last; public static Harmony H; public static int Gen; static readonly HashSet<System.Reflection.Assembly> Seen = new HashSet<System.Reflection.Assembly>();
        // hooks set Ctx.Asm from the patched method, so every call uses the generation that is actually running
        public static Type Growth { get { var a = Ctx.Asm ?? Last; return a?.GetType("Growth"); } }
        public static Type Path { get { var a = Ctx.Asm ?? Last; return a?.GetType("GrowthPath"); } }
        public static void Attach(System.Reflection.Assembly a)
        {
            try
            {
                if (!Seen.Add(a)) return; Last = a; Gen++;
                Type g = a.GetType("Growth"), p = a.GetType("GrowthPath");
                if (g == null || p == null) { Plugin.I.Log.LogWarning("growthv2: generation " + Gen + " has no Growth/GrowthPath - not patched"); return; }
                Plugin.PatchAll(H, g, p);
                Plugin.I.Log.LogInfo("growthv2: patched core generation " + Gen + " (" + a.GetName().Version + ", " + a.GetHashCode() + ")");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: attach failed - " + e.Message); }
        }
    }

    public static class Ctx
    {
        [ThreadStatic] public static object User; [ThreadStatic] public static DateTime Day; [ThreadStatic] public static System.Reflection.Assembly Asm;
        public static void Reset() { Counter = 0; Changed = 0; QBar = 0.6f; QN = 0; ShapeBefore.Clear(); ShapeAfter.Clear(); }
        public static HashSet<int> SeenAsm = new HashSet<int>(); public static float QBar = 0.6f; public static int QN; public static int Counter, Changed; public static Dictionary<int, int> ShapeBefore = new Dictionary<int, int>(), ShapeAfter = new Dictionary<int, int>();
        public static float Attr(object user, int idx)
        {
            try { var a = user.GetType().GetProperty("Attributes").GetValue(user); var gv = a.GetType().GetMethod("GetValue");
                  var pt = gv.GetParameters()[0].ParameterType; return Convert.ToSingle(gv.Invoke(a, new[] { pt.IsEnum ? Enum.ToObject(pt, idx) : (object)idx })); }
            catch { return float.NaN; }
        }
        public static float Num(object user, string prop) { try { return Convert.ToSingle(user.GetType().GetProperty(prop).GetValue(user)); } catch { return float.NaN; } }
    }

    public static class Th
    {
        static Dictionary<string, float> D = new Dictionary<string, float>();
        public static void Load(string f)
        {
            if (!File.Exists(f)) { Plugin.I.Log.LogWarning("growthv2: theta file missing " + f); return; }
            foreach (var l in File.ReadAllLines(f)) { var s = l.Split('='); if (s.Length == 2 && !l.StartsWith("#")) D[s[0].Trim()] = float.Parse(s[1], CultureInfo.InvariantCulture); }
        }
        public static bool Has(string k) { return D.ContainsKey(k); }
        public static float G(string k) { return D.TryGetValue(k, out var v) ? v : 0f; }
    }


    // Deep patches: replace hard-coded float constants inside the mod's own IL with values from growthv2-theta.txt.
    // Every replacement is "Th.Get(key, original)": a missing key keeps the mod's original number, so the patch is inert until configured.
    public static class Tx
    {
        public static float Get(string key, float original) { return Th.Has(key) ? Th.G(key) : original; }
        static readonly System.Reflection.MethodInfo GetM = typeof(Tx).GetMethod(nameof(Get));
        static bool IsF(CodeInstruction c, float v) { return c.opcode == System.Reflection.Emit.OpCodes.Ldc_R4 && c.operand is float f && Math.Abs(f - v) < 1e-5f; }
        static CodeInstruction[] Rep(string key, float orig) { return new[] { new CodeInstruction(System.Reflection.Emit.OpCodes.Ldstr, key), new CodeInstruction(System.Reflection.Emit.OpCodes.Ldc_R4, orig), new CodeInstruction(System.Reflection.Emit.OpCodes.Call, GetM) }; }
        public static int Count;
        static IEnumerable<CodeInstruction> Run(IEnumerable<CodeInstruction> src, Func<List<CodeInstruction>, int, string> keyAt)
        {   // keyAt returns the config key for the constant at index i, or null to keep it
            var l = new List<CodeInstruction>(src);
            for (int i = 0; i < l.Count; i++)
            {
                string k = l[i].opcode == System.Reflection.Emit.OpCodes.Ldc_R4 ? keyAt(l, i) : null;
                if (k == null) { yield return l[i]; continue; }
                Count++; var r = Rep(k, (float)l[i].operand);
                r[0].labels.AddRange(l[i].labels); r[0].blocks.AddRange(l[i].blocks); yield return r[0]; yield return r[1]; yield return r[2];
            }
        }
        static bool Op(List<CodeInstruction> l, int i, System.Reflection.Emit.OpCode o) { return i >= 0 && i < l.Count && l[i].opcode == o; }
        public static IEnumerable<CodeInstruction> OwnT(IEnumerable<CodeInstruction> s) => Run(s, (l, i) =>
            IsF(l[i], 0.0204f) ? "age_rate" : IsF(l[i], 31f) ? "age2_start" : IsF(l[i], 0.25f) ? "job_lift" : IsF(l[i], 0.5f) ? "age2_ratio" : IsF(l[i], 2f) ? "slide_cap" : null);
        public static IEnumerable<CodeInstruction> TargetT(IEnumerable<CodeInstruction> s) => Run(s, (l, i) =>
        {   // tau = Tau/(1+0.1*Q)  and  G = exp(LogG + 0.12*Q)
            if (IsF(l[i], 0.1f) && i > 0 && IsF(l[i - 1], 1f) && i + 1 < l.Count && l[i + 1].opcode == System.Reflection.Emit.OpCodes.Ldloc_S || IsF(l[i], 0.1f) && i > 0 && IsF(l[i - 1], 1f) && i + 1 < l.Count && l[i + 1].opcode == System.Reflection.Emit.OpCodes.Ldloc_0) return "q_tau";
            if (IsF(l[i], 0.12f)) return "q_g"; return null;
        });
        public static IEnumerable<CodeInstruction> StepT(IEnumerable<CodeInstruction> s) => Run(s, (l, i) =>
        {
            // coach signal Q = clamp((ratio-1.05)/0.1,-1,1)
            if (IsF(l[i], 1.05f) && Op(l, i + 1, System.Reflection.Emit.OpCodes.Sub) && i + 2 < l.Count && IsF(l[i + 2], 0.1f)) return "q_center";
            if (IsF(l[i], 0.1f) && i > 1 && IsF(l[i - 2], 1.05f) && Op(l, i + 1, System.Reflection.Emit.OpCodes.Div)) return "q_width";
            // decline pace: age>=Onset ? (age<31 ? 0.8 : 1.3) : 0
            if (IsF(l[i], 31f) && i + 2 < l.Count && l[i + 1].opcode == System.Reflection.Emit.OpCodes.Blt_S && IsF(l[i + 2], 1.3f)) return "dec_age2";
            if (IsF(l[i], 1.3f) && i > 1 && IsF(l[i - 2], 31f)) return "dec_mult_old";
            if (IsF(l[i], 0.8f) && i > 2 && IsF(l[i - 2], 1.3f)) return "dec_mult_mid";
            // attribute-level decline from age 31
            if (IsF(l[i], 31f) && i + 1 < l.Count && l[i + 1].opcode == System.Reflection.Emit.OpCodes.Blt_Un_S) return "attr_dec_age";
            if (IsF(l[i], 0.04794521f)) return "attr_dec_rate";
            if (IsF(l[i], 0.005753425f)) return "attr_dec_floor";
            return null;
        });
        public static bool ProductivityPre(ref float __result, object pl, float pro, DateTime today)
        {   // replace the noisy multiplier by a mostly deterministic one: mean = prod_base + prod_slope*P, small noise
            if (!Th.Has("prod_base")) return true;
            float p = pro; uint h = 2166136261; foreach (char c in Convert.ToString(pl?.GetType().GetField("Key")?.GetValue(pl)) + today.Ticks) { h ^= c; h *= 16777619; }
            float n = (((h >> 8) & 0xFFFF) / 65535f + ((h >> 24) & 0xFF) / 255f - 1f) * 1.2f;
            __result = Math.Max(0.1f, Th.G("prod_base") + Th.G("prod_slope") * p + Th.G("prod_noise") * n); return false;
        }
        public static void Apply(Harmony h, Type gt, Type pt)
        {
            if (Plugin.UseTranspilers.Value) { T(h, pt, "Own", nameof(OwnT)); T(h, pt, "Target", nameof(TargetT)); T(h, gt, "Step", nameof(StepT)); }
            var pm = AccessTools.Method(gt, "Productivity"); if (Plugin.UseProd.Value && pm != null) h.Patch(pm, new HarmonyMethod(typeof(Tx).GetMethod(nameof(ProductivityPre))));
            Plugin.I.Log.LogInfo("growthv2: deep patches installed, " + Count + " constants wired (inert until growthv2-theta.txt defines their keys)");
        }
        static void T(Harmony h, Type t, string name, string tr)
        {
            var m = AccessTools.Method(t, name); if (m == null) { Plugin.I.Log.LogWarning("growthv2: deep patch target missing " + t?.Name + "." + name); return; }
            try { h.Patch(m, transpiler: new HarmonyMethod(typeof(Tx).GetMethod(tr))); } catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: transpiler " + name + " failed - " + e.Message); }
        }
    }

    public static class Shape
    {
        static float[,][] T = new float[6, 4][];
        public static void Load(string f)
        {
            if (!File.Exists(f)) { Plugin.I.Log.LogWarning("growthv2: shape table missing " + f); return; }
            foreach (var l in File.ReadAllLines(f)) { if (l.StartsWith("#") || l.Trim() == "") continue; var s = l.Split('\t');
                int ab = int.Parse(s[0]), sb = int.Parse(s[1]); T[ab, sb] = new[] { P.F(s[2]), P.F(s[3]), P.F(s[4]), P.F(s[5]) }; }
        }
        public static float[] Get(int ab, int sb) { for (int k = sb; k >= 0; k--) if (T[ab, k] != null) return (float[])T[ab, k].Clone(); for (int k = sb; k < 4; k++) if (T[ab, k] != null) return (float[])T[ab, k].Clone(); return new[] { .5f, .2f, .3f, 0f }; }
    }

    public static class P
    {
        public static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        // hard anchor: a player's potential may drift at most pot_shift_cap rating units (4 per star) above the value drawn for him,
        // otherwise rating -> bigger club -> higher ceiling -> more rating runs away (a 3-star rifler became a 5-star one in two years)
        public static void PotOfPost(ref float __result, object pl, string id)
        {
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("pot_shift_cap") || pl == null) return;
                float drawn = Convert.ToSingle(pl.GetType().GetField("PotDrawn").GetValue(pl)); if (drawn < 0f) return;
                float cap = drawn + Th.G("pot_shift_cap"); if (__result > cap) __result = cap;
            }
            catch { }
        }
        public static void StepPre(object p, DateTime today, MethodBase __originalMethod) { Ctx.Asm = __originalMethod?.DeclaringType?.Assembly; Ctx.User = p; Ctx.Day = today; }

        // Ambition: deterministic from the player id, nudged by Productivity/Loyalty; stored/displayed via AmbitionLabel
        public static float Ambition(string id, float prod, float loy)
        {
            uint h = 2166136261; foreach (char c in id) { h ^= c; h *= 16777619; }
            float u = ((h >> 8) & 0xFFFF) / 65535f, u2 = ((h >> 24) & 0xFF) / 255f; float n = (u + u2 - 1f) * 1.2f;
            return Math.Max(0f, Math.Min(1f, 0.5f + 0.3f * (prod / 20f - 0.5f) + 0.1f * (loy / 20f - 0.5f) + 0.2f * n));
        }
        public static string AmbitionLabel(float amb, float det, float lead, float loy)
        {
            if (lead >= 16f && amb > 0.55f) return "Natural leader";
            if (amb > 0.75f && det > 0.6f) return "Driven"; if (amb > 0.75f) return "Hungry";
            if (amb < 0.25f && det < 0.4f) return "Complacent"; if (amb < 0.3f) return "Content";
            if (loy > 15f) return "Loyal"; return "Balanced";
        }

        public static readonly HashSet<string> V2Arcs = new HashSet<string>();
        static float Exp(double x) { return (float)Math.Exp(x); }
        static float Clamp(float x, float lo, float hi) { return Math.Max(lo, Math.Min(hi, x)); }
        // shared per-player inputs: playing time (maps per year), determination, ambition, coaching, environment
        static bool Inputs(object user, string id, float coachQ, float job, object day, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr)
        {
            pt = det = amb = co = ev = 0.5f; mapsYr = 0f;
            float prod = Ctx.Attr(user, 12), loy = Ctx.Attr(user, 14); det = Clamp(prod / 20f, 0f, 1f); amb = Ambition(id, prod, loy);
            try { var gt = Core.Growth; var dn = AccessTools.Method(gt, "DayNo").Invoke(null, new object[] { day });
                  mapsYr = Convert.ToSingle(AccessTools.Method(gt, "Maps90").Invoke(null, new[] { user, dn })) * 4f; } catch { }
            pt = 1f - Exp(-mapsYr / 70f); co = Clamp(0.5f + 0.5f * coachQ, 0f, 1f); ev = 1f / (1f + Exp(-(job + 0.3f) / 0.6f)); return true;
        }
        static float Pot(string id, float fallback)
        {
            try { var gt = Core.Growth; var plans = AccessTools.Field(gt, "_plans").GetValue(null); var item = plans.GetType().GetMethod("get_Item").Invoke(plans, new object[] { id });
                  return Convert.ToSingle(item.GetType().GetField("Pot").GetValue(item)) / 4f; } catch { return fallback; }
        }
        public static void TargetPre(object pl, string id, float age, DateTime today, ref float workClock, MethodBase __originalMethod)
        {
            Ctx.Asm = __originalMethod?.DeclaringType?.Assembly;   // arg 9 = the mod's playing-time factor (clock rate = 0.5 * arg9); replace it with the V2 clock rate
            try
            {
                if (!Plugin.Apply.Value) return; bool isV2; lock (V2Arcs) isV2 = V2Arcs.Contains(id); if (!isV2) return; var user = pl;
                Inputs(user, id, 0f, 0f, today, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr);
                float speed = 0.75f + 0.5f * ((1f - Plugin.AmbW.Value) * det + Plugin.AmbW.Value * amb);
                float rate = (Th.G("te_base") + Th.G("te_slope") * (1f - Exp(-mapsYr / 70f))) * (0.85f + 0.3f * speed) * (1f + Th.G("te_prime") * (age > 19f && age <= 25f ? 1f : 0f));
                workClock = rate / 0.5f;
            }
            catch (Exception e) { if (Ctx.Counter++ < 5) Plugin.I.Log.LogWarning("growthv2: TargetPre - " + e.Message); }
        }
        public static void DrawPost(object __result, string key, float age0, float R, MethodBase __originalMethod)
        {
            Ctx.Asm = __originalMethod?.DeclaringType?.Assembly;
            try
            {
                if (__result == null || Ctx.User == null) return;
                if (Ctx.SeenAsm.Add(Ctx.Asm?.GetHashCode() ?? 0)) Plugin.I.Log.LogInfo("growthv2: first arc drawn by core copy " + (Ctx.Asm?.GetHashCode() ?? 0) + " (Apply=" + Plugin.Apply.Value + ")");
                var rt = __result.GetType(); string id = key; float age = age0, stars = R / 4f;
                float q0 = Convert.ToSingle(rt.GetField("Q").GetValue(__result)), job = 0f; try { job = Convert.ToSingle(rt.GetField("Job").GetValue(__result)); } catch { }
                Inputs(Ctx.User, id, q0, job, Ctx.Day == default ? DateTime.Today : Ctx.Day, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr);
                float qq = 0.45f * pt + 0.30f * co + 0.25f * ev + Th.G("qshift"); float speed = 0.75f + 0.5f * ((1f - Plugin.AmbW.Value) * det + Plugin.AmbW.Value * amb);
                float head = Math.Max(0f, Pot(id, stars + 0.5f) - stars);
                int ab = age <= 17 ? 0 : age <= 19 ? 1 : age <= 21 ? 2 : age <= 24 ? 3 : age <= 27 ? 4 : 5; int sb = stars < 1.5f ? 0 : stars < 2.5f ? 1 : stars < 3.5f ? 2 : 3;
                var p = Shape.Get(ab, sb); float[] w; float q = qq, q00 = Th.G("q0");
                if (Th.G("auto_q0") > 0.5f) { Ctx.QBar = Ctx.QN++ < 50 ? (Ctx.QBar * Ctx.QN + qq) / (Ctx.QN + 1f) : Ctx.QBar * 0.99f + qq * 0.01f; q00 = Ctx.QBar - Th.G("q_off"); }   // world-neutral centring: a shifted quality scale cannot inflate/deflate the game
                if (age <= Th.G("young_lim")) w = new[] { p[0], p[1] * Exp(Th.G("riser_k") * (q - q00)) * (1f + Th.G("head_w") * head) * (1f + Th.G("young_riser_boost") * (age <= 19 ? 1f : 0f)) + Th.G("prime_riser") * (q > q00 ? 1f : 0f) * head, p[2] * Exp(-Th.G("fader_k") * (q - q00)) * Th.G("fader_young"), p[3] };
                else { float fa = Clamp((age - Th.G("fa_start")) / Th.G("fa_scale"), Th.G("fa_floor") > 0 ? Th.G("fa_floor") : 0.05f, 0.9f); w = new[] { p[0] * (1f - fa) * 0.5f + 0.02f, p[1] * Th.G("old_riser"), fa * Exp(-1.5 * (q - q00)) + 0.02f, p[3] * Th.G("old_riser") }; }
                float sum = w[0] + w[1] + w[2] + w[3]; uint hh = 2166136261; foreach (char c in id + "|v2|" + Ctx.Counter) { hh ^= c; hh *= 16777619; }
                float r = ((hh >> 8) & 0xFFFFFF) / 16777215f * sum; int newShape = r < w[0] ? 0 : r < w[0] + w[1] ? 1 : r < w[0] + w[1] + w[2] ? 2 : 3;
                var fShape = rt.GetField("Shape"); int old = Convert.ToInt32(fShape.GetValue(__result));
                Ctx.Counter++; Ctx.ShapeBefore[old] = (Ctx.ShapeBefore.TryGetValue(old, out var a) ? a : 0) + 1; Ctx.ShapeAfter[newShape] = (Ctx.ShapeAfter.TryGetValue(newShape, out var b) ? b : 0) + 1;
                if (Ctx.Counter % 500 == 0) Plugin.I.Log.LogInfo("growthv2: " + Ctx.Counter + " arcs drawn; shapes (mod) " + Fmt(Ctx.ShapeBefore) + " -> v2 " + Fmt(Ctx.ShapeAfter));
                if (!Plugin.Apply.Value) return;
                // strength mixture: only a share s of arcs (by age band, damped for stars >= 3.3) get the V2 arc; the rest keep the mod's own arc
                float sBand = Th.Has("s_" + ab) ? Th.G("s_" + ab) : 1f; float eFrom = Th.Has("elite_from") ? Th.G("elite_from") : 3.3f, eTo = Th.Has("elite_to") ? Th.G("elite_to") : 4.5f, eDamp = Th.Has("elite_damp") ? Th.G("elite_damp") : 0.8f; float damp = 1f - eDamp * Clamp((stars - eFrom) / Math.Max(0.05f, eTo - eFrom), 0f, 1f); float sEff = sBand * damp;
                uint h2 = 2166136261; foreach (char c in id + "|mix|" + Ctx.Counter) { h2 ^= c; h2 *= 16777619; } float u2 = ((h2 >> 8) & 0xFFFFFF) / 16777215f;
                lock (V2Arcs) { if (u2 >= sEff) { V2Arcs.Remove(id); return; } V2Arcs.Add(id); }
                fShape.SetValue(__result, Convert.ChangeType(newShape, fShape.FieldType));
                SetF(rt, __result, "LogG", f => Math.Min(f + Th.G("speed_lg") * (float)Math.Log(speed) + Th.G("q_gain") * (q - q00), Th.Has("logg_max") ? Th.G("logg_max") : 9f));
                SetF(rt, __result, "A", f => Math.Max(f, Th.G("A_min") + Th.G("A_amb") * (amb - 0.5f)));
                if (age <= Th.G("young_lim")) SetF(rt, __result, "Sl", f => f * Th.G("sl_young"));
                if (newShape == 1) SetF(rt, __result, "D", f => f * Th.G("d_mult"));
                SetF(rt, __result, "Q", f => Clamp((q - q00) / 0.25f, -1f, 1f));
                Ctx.Changed++;
            }
            catch (Exception e) { if (Ctx.Counter++ < 5) Plugin.I.Log.LogWarning("growthv2: DrawPost - " + e.Message); }
        }
        static void SetF(Type t, object o, string n, Func<float, float> f) { var fi = t.GetField(n); if (fi == null) return; fi.SetValue(o, Convert.ChangeType(f(Convert.ToSingle(fi.GetValue(o))), fi.FieldType)); }
        static string Fmt(Dictionary<int, int> d) { var s = ""; for (int i = 0; i < 4; i++) s += (d.TryGetValue(i, out var v) ? v : 0) + (i < 3 ? "/" : ""); return s; }
    }
}
