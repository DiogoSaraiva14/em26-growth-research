using System;
using System.Collections.Generic;
using System.Linq;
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
    [BepInPlugin("local.em26.growthv2", "EM26 Growth V2", "0.9.10")]
    public class Plugin : BasePlugin
    {
        public static Plugin I; public static ConfigEntry<bool> Apply, UseTranspilers, UseArcPatch, UseProd, UsePrimes; public static ConfigEntry<int> Stage; public static ConfigEntry<float> WPlay, WCoach, WEnv, AmbW;
        public static string StateDir;
        public override void Load()
        {
            I = this;
            Apply = Config.Bind("General", "Apply", false, "false = shadow mode (log only); true = change the arcs");
            Stage = Config.Bind("Safety", "Stage", 4, "bisect aid: 0 = nothing patched, 1 = +Step hook, 2 = +Draw hook, 3 = +Target hook, 4 = +constant rewrites");
            UseTranspilers = Config.Bind("Safety", "Transpilers", true, "patch hard-coded constants inside the mod (Own/Target/Step)");
            UseArcPatch = Config.Bind("Safety", "ArcPatch", true, "re-draw career arcs (Draw/Target/Step hooks)");
            UsePrimes = Config.Bind("Safety", "Primes", true, "earned potential boosts (needs the per-map hook)");
            UseProd = Config.Bind("Safety", "Productivity", true, "replace the noisy determination multiplier");
            WPlay = Config.Bind("Weights", "PlayingTime", 0.45f, "Q weight of playing time");
            WCoach = Config.Bind("Weights", "Coaching", 0.30f, "Q weight of coaching");
            WEnv = Config.Bind("Weights", "Environment", 0.25f, "Q weight of competition level");
            AmbW = Config.Bind("Weights", "AmbitionShare", 0f, "share of the speed term that comes from Ambition (rest = Determination)");
            StateDir = Path.Combine(Paths.BepInExRootPath, "emskin");
            Core.H = new Harmony("local.em26.growthv2");
            var ver = Path.Combine(StateDir, "version.txt"); string v = File.Exists(ver) ? File.ReadAllText(ver).Trim() : "?";
            if (!v.StartsWith("4.1.1")) { Log.LogWarning("growthv2: mod version '" + v + "' is not 4.1.1 - patches not applied (re-check the IL first)"); return; }
            string dir = Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            Shape.Load(Path.Combine(dir, "growthv2-shape-table.tsv")); Apex.Load(Path.Combine(dir, "growthv2-apex.txt")); Th.Load(Path.Combine(dir, "growthv2-theta.txt")); Nicks.Load(Path.Combine(dir, "growthv2-nicks.txt")); Nicks.LoadNames(Path.Combine(dir, "growthv2-names.txt"));
            AppDomain.CurrentDomain.AssemblyLoad += (s, e) => { if (e.LoadedAssembly.GetName().Name == "EMSkinCore") Core.Attach(e.LoadedAssembly); };
            System.Reflection.Assembly cur = null; foreach (var a in AppDomain.CurrentDomain.GetAssemblies()) if (a.GetName().Name == "EMSkinCore") cur = a;
            Skip.Hook(Core.H); Loans.Hook(Core.H); Mood.Hook(Core.H);
            if (cur != null) Core.Attach(cur); else Log.LogInfo("growthv2: core not loaded yet - waiting for it");
            Log.LogInfo("growthv2: loaded, mode = " + (Apply.Value ? "APPLY" : "SHADOW (log only)"));
        }
        public static void PatchAll(Harmony h, Type growth, Type path)
        {
            int st = Stage.Value; I.Log.LogInfo("growthv2: stage " + st);
            if (UseArcPatch.Value) { if (st >= 1) Patch(h, growth, "Step", nameof(P.StepPre), nameof(P.StepPost)); if (st >= 2) Patch(h, path, "Draw", null, nameof(P.DrawPost)); if (st >= 3) { Patch(h, path, "Target", nameof(P.TargetPre), null); Patch(h, growth, "PotOf", null, nameof(P.PotOfPost)); } }
            if (UsePrimes.Value && st >= 3) InstallLedger(h);
            if (st >= 3) Gen.Install(h);
            if (!Checks.Run()) Plugin.I.Log.LogError("growthv2: self-check failed");
            SeasonCache.Hook(h, growth.Assembly); LeanMaps.Install(); AiMemory.Hook(h, growth.Assembly); StepDown.Hook(h, growth.Assembly); DebutPace.Hook(h, growth.Assembly); StallFix.Hook(h, growth.Assembly); AcademyAsk.Hook(h, growth.Assembly); Nicks.Hook(h, growth.Assembly); Interest.Hook(h, growth.Assembly); LoanPass.Hook(h, growth.Assembly); FastForward.Hook(h, growth.Assembly);
            if (st >= 3) Fit.HookReport(h, growth.Assembly);
            if (st >= 4) Tx.Apply(h, growth, path);
        }
        static bool ledgerOn;
        static void InstallLedger(Harmony h)
        {
            if (ledgerOn) return;
            try
            {
                var fe = GT.Get("FormEngine"); var m = fe?.GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.NonPublic).FirstOrDefault(x => x.Name == "UpdateFormAfterMap" && x.GetParameters().Length == 3);
                if (m == null) { I.Log.LogWarning("growthv2: FormEngine.UpdateFormAfterMap(player, record, bool) not found - primes off"); return; }
                h.Patch(m, null, new HarmonyMethod(typeof(Ledger).GetMethod(nameof(Ledger.AfterMapPost)))); ledgerOn = true; I.Log.LogInfo("growthv2: prime ledger hooked on " + m.DeclaringType.Name + "." + m.Name);
            }
            catch (Exception e) { I.Log.LogWarning("growthv2: ledger hook failed - " + e.Message); }
        }
        static void Patch(Harmony h, Type t, string name, string pre, string post)
        {
            var m = AccessTools.Method(t, name); if (m == null) { I.Log.LogWarning("growthv2: " + t.Name + "." + name + " not found"); return; }
            h.Patch(m, pre == null ? null : new HarmonyMethod(typeof(P).GetMethod(pre)), post == null ? null : new HarmonyMethod(typeof(P).GetMethod(post)));
        }
    }

    // Per-player context captured when the mod's weekly Step starts (Draw is called from inside Step -> Target).
    // The iamgri mod reloads its whole core (a new EMSkinCore assembly) every time a game is left, so patches must follow the newest generation.
    public static class GT
    {
        static readonly Dictionary<string, Type> C = new Dictionary<string, Type>();
        public static Type Get(string name)
        {
            lock (C) { if (C.TryGetValue(name, out var t)) return t; t = typeof(DataPlayer).Assembly.GetType(name); if (t == null) { try { t = AccessTools.TypeByName(name); } catch { } } C[name] = t; return t; }
        }
    }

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
                if (!Seen.Add(a)) return; Last = a; Gen++; State.Reset();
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
        public static HashSet<int> SeenAsm = new HashSet<int>(); public static float QBar = 0.6f; public static int QN; public static int Counter, Changed, Errs; public static Dictionary<int, int> ShapeBefore = new Dictionary<int, int>(), ShapeAfter = new Dictionary<int, int>();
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
        public static float Get(string key, float original) { if (!Th.Has(key)) return original; return key == "aim_drain" ? original * Fit.AimFactor(Ctx.User) : Th.G(key); }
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
            if (IsF(l[i], 0.2f) && Enumerable.Range(i + 1, 4).Any(j => j < l.Count && IsF(l[j], 29f))) return "aim_drain";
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
            if (IsF(l[i], 0.6f) && i > 1 && Op(l, i - 1, System.Reflection.Emit.OpCodes.Sub) && IsF(l[i - 2], 31f)) return "old_extra_slope";   // extra yearly loss from age 31: min(2, (age-31) x 0.6)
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


    // ---- Prime system: temporary, earned potential boost (max 2 per player, ever) -------------------------------------------
    // A player earns a prime when his tournament rating (HLTV-2.0-style, rebuilt from the per-map records) is >= a threshold in 3 separate
    // events of the same tier group within one calendar year, and he carried his team (rating >= team mean + carry). Bonus and length depend on the group.
    public static class Primes
    {
        public class Prime { public string Id, Nick, Group; public float Bonus; public int Start, End; }
        static readonly Dictionary<string, List<Prime>> By = new Dictionary<string, List<Prime>>(); static string path; static int loadedSlot = -2;
        static int DayNo(DateTime d) { try { return Convert.ToInt32(AccessTools.Method(Core.Growth, "DayNo").Invoke(null, new object[] { d })); } catch { return (int)(d - new DateTime(2000, 1, 1)).TotalDays; } }
        static DateTime cd; static int cdn; public static int Today { get { var d = (Ctx.Day != default ? Ctx.Day : Gen.Last != default ? Gen.Last : DateTime.Today).Date; if (d != cd) { cdn = DayNo(d); cd = d; } return cdn; } }
        public static void Forget() { loadedSlot = -2; }
        public static void Ensure() { EnsureLoaded(); }
        static void EnsureLoaded()
        {
            int slot = -1; try { slot = Convert.ToInt32(AccessTools.Method(Core.Growth, "Slot").Invoke(null, null)); } catch { }
            if (slot == loadedSlot) return; Ledger.Load(slot); lock (By)
            {
                loadedSlot = slot; By.Clear(); path = Path.Combine(Plugin.StateDir, "growthv2-primes-" + slot + ".tsv");
                if (File.Exists(path)) foreach (var l in File.ReadAllLines(path)) { var f = l.Split('\t'); if (f.Length < 7 || !int.TryParse(f[4], out _) || !int.TryParse(f[5], out _)) continue; Add(new Prime { Id = f[0], Nick = f[1], Group = f[2], Bonus = P.F(f[3]), Start = int.Parse(f[4]), End = int.Parse(f[5]) }); }
                Plugin.I.Log.LogInfo("growthv2: primes - slot " + slot + ", " + By.Count + " players with primes loaded");
            }
        }
        static void Add(Prime p) { if (!By.TryGetValue(p.Id, out var l)) By[p.Id] = l = new List<Prime>(); l.Add(p); }
        public static float ActiveBonus(string id, int day) { EnsureLoaded(); lock (By) { if (!By.TryGetValue(id, out var l)) return 0f; float b = 0f; foreach (var p in l) if (day >= p.Start && day < p.End && p.Bonus > b) b = p.Bonus; return b; } }
        public static bool TryGrant(string id, string nick, string group, float bonus, int years, int day)
        {
            EnsureLoaded(); lock (By)
            {
                By.TryGetValue(id, out var l); int n = l == null ? 0 : l.Count; if (n >= (int)(Th.Has("max_primes") ? Th.G("max_primes") : 2f)) return false;
                int gap = (int)(Th.Has("prime_gap_days") ? Th.G("prime_gap_days") : 730f); if (l != null) foreach (var p in l) if (day < p.End + gap || (group == "elite" && p.Group == "elite")) return false;
                Add(new Prime { Id = id, Nick = nick, Group = group, Bonus = bonus, Start = day, End = day + 365 * years });
                var sb = new System.Text.StringBuilder(); foreach (var kv in By) foreach (var p in kv.Value) sb.Append(p.Id).Append('\t').Append((p.Nick ?? "").Replace('\t', ' ')).Append('\t').Append(p.Group).Append('\t').Append(p.Bonus.ToString(CultureInfo.InvariantCulture)).Append('\t').Append(p.Start).Append('\t').Append(p.End).Append("\t-\n");
                try { File.WriteAllText(path + ".tmp", sb.ToString()); File.Move(path + ".tmp", path, true); } catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: primes save - " + e.Message); }
                return true;
            }
        }
        public static List<string> Expired(int from, int to) { EnsureLoaded(); var r = new List<string>(); lock (By) foreach (var kv in By) foreach (var p in kv.Value) if (p.End > from && p.End <= to) { r.Add(kv.Key); break; } return r; }
        static float ActiveBonusLocked(List<Prime> l, int day) { float b = 0f; if (l != null) foreach (var p in l) if (day >= p.Start && day < p.End && p.Bonus > b) b = p.Bonus; return b; }
    }

    public static class Ledger
    {
        class Acc { public string Tour, Team, Id, Nick; public int Tier; public string Role; public DateTime Last; public float Stars; public int Maps, Rounds, K, D, A, Dmg, Kast; public bool Done; public float Rating; }
        static readonly Dictionary<string, Acc> A = new Dictionary<string, Acc>(); static readonly Dictionary<string, List<float>> Qual = new Dictionary<string, List<float>>(); static readonly Dictionary<string, List<DateTime>> QualDay = new Dictionary<string, List<DateTime>>();
        static readonly HashSet<string> SeenTier = new HashSet<string>(); static readonly Dictionary<string, DateTime> EliteSeen = new Dictionary<string, DateTime>(); static int lastEval = int.MinValue; public static int Granted;
        static MethodInfo TdbM;
        // shortcut: not saved, so it refills over the first events after a restart; persist it if requests come too late
        static readonly Dictionary<string, int> Standout = new Dictionary<string, int>();
        public static int Streak(int streak, float above, float rating, float need) { return above >= need && rating >= 1.1f ? streak + 1 : 0; }
        public static int Standouts(string id, string team) { lock (A) return Standout.TryGetValue(team + "|" + id, out var n) ? n : 0; }
        static object Prop(object o, string n) { try { return o?.GetType().GetProperty(n)?.GetValue(o); } catch { return null; } }
        static int I(object o) { try { return Convert.ToInt32(o); } catch { return 0; } }
        public static void AfterMapPost(object __0, object __1)
        {
            try
            {
                if (!Plugin.Apply.Value || !Plugin.UsePrimes.Value || __0 == null || __1 == null) return;
                string id = Convert.ToString(Prop(__0, "Id")), nick = Convert.ToString(Prop(__0, "Nick")), team = Convert.ToString(Prop(__0, "TeamId")); if (string.IsNullOrEmpty(team)) return;
                var m = TdbM ?? (TdbM = AccessTools.Method(GT.Get("DataTournaments"), "TryGetTeamActiveTournament")); if (m == null) return;
                var args = new object[] { team, null }; if (!(bool)m.Invoke(null, args) || args[1] == null) return;
                object t = args[1]; string tid = Convert.ToString(Prop(t, "Id")), tname = Convert.ToString(Prop(t, "Name")); int tier = I(Prop(t, "Tier"));
                if (SeenTier.Add(tier + "|" + tname.Split(' ')[0])) Plugin.I.Log.LogInfo("growthv2: ledger sees tier value " + tier + " for '" + tname + "'");
                var rr = Prop(__1, "RoundResults"); int rounds = I(rr?.GetType().GetProperty("Count")?.GetValue(rr)); if (rounds <= 0) return;
                if (Gen.Last == default && Ctx.Day == default) return;
                Primes.Ensure(); string key = tid + "|" + id; lock (A)
                {
                    if (!A.TryGetValue(key, out var a)) A[key] = a = new Acc { Tour = tid, Team = team, Id = id, Nick = nick, Tier = tier, Role = RoleOf(__0) };
                    { float st = Ctx.Num(__0, "Rating") / 4f; if (!float.IsNaN(st)) a.Stars = st; } a.Maps++; a.Rounds += rounds; a.K += I(Prop(__1, "Kills")); a.D += I(Prop(__1, "Deaths")); a.A += I(Prop(__1, "Assists")); a.Dmg += I(Prop(__1, "Damage")); a.Kast += I(Prop(__1, "KASTCount")); a.Last = Gen.Last != default ? Gen.Last : Ctx.Day; dirty = true; if (GroupOf(tier) == "elite") EliteSeen[team] = a.Last;   // Ctx.Day is thread-static and empty on the thread that records maps
                }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: ledger map - " + e.Message); }
        }
        static bool dirty; static string file;
        static string T(DateTime d) { return d.Ticks.ToString(CultureInfo.InvariantCulture); }
        static DateTime D(string s) { return new DateTime(long.Parse(s, CultureInfo.InvariantCulture)); }
        public static void Load(int slot)
        {
            lock (A)
            {
                A.Clear(); Qual.Clear(); QualDay.Clear(); EliteSeen.Clear(); Standout.Clear(); dirty = false; lastEval = int.MinValue; file = Path.Combine(Plugin.StateDir, "growthv2-ledger-" + slot + ".tsv");
                if (!File.Exists(file)) return;
                foreach (var l in File.ReadAllLines(file))
                {
                    try
                    {
                        var f = l.Split('\t');
                        if (f[0] == "A") A[f[1]] = new Acc { Tour = f[2], Team = f[3], Id = f[4], Nick = f[5], Tier = int.Parse(f[6]), Role = f[7], Last = D(f[8]), Stars = P.F(f[9]), Maps = int.Parse(f[10]), Rounds = int.Parse(f[11]), K = int.Parse(f[12]), D = int.Parse(f[13]), A = int.Parse(f[14]), Dmg = int.Parse(f[15]), Kast = int.Parse(f[16]) };
                        else if (f[0] == "Q") { if (!Qual.TryGetValue(f[1], out var q)) { Qual[f[1]] = q = new List<float>(); QualDay[f[1]] = new List<DateTime>(); } q.Add(P.F(f[2])); QualDay[f[1]].Add(D(f[3])); }
                        else if (f[0] == "E") EliteSeen[f[1]] = D(f[2]);
                        else if (f[0] == "B") { Ctx.QBar = P.F(f[1]); Ctx.QN = int.Parse(f[2]); }
                    }
                    catch { }
                }
            }
        }
        static void Store()
        {   // caller holds the lock on A
            if (file == null) return; var c = CultureInfo.InvariantCulture; var sb = new System.Text.StringBuilder();
            foreach (var kv in A) { var a = kv.Value; if (a.Done) continue; sb.Append(string.Join("\t", "A", kv.Key, a.Tour, a.Team, a.Id, (a.Nick ?? "").Replace('\t', ' '), a.Tier, a.Role, T(a.Last), a.Stars.ToString(c), a.Maps, a.Rounds, a.K, a.D, a.A, a.Dmg, a.Kast)).Append('\n'); }
            foreach (var kv in Qual) for (int i = 0; i < kv.Value.Count; i++) sb.Append(string.Join("\t", "Q", kv.Key, kv.Value[i].ToString(c), T(QualDay[kv.Key][i]))).Append('\n');
            foreach (var kv in EliteSeen) sb.Append(string.Join("\t", "E", kv.Key, T(kv.Value))).Append('\n');
            sb.Append(string.Join("\t", "B", Ctx.QBar.ToString(c), Ctx.QN)).Append('\n');
            try { File.WriteAllText(file + ".tmp", sb.ToString()); File.Move(file + ".tmp", file, true); dirty = false; } catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: ledger save - " + e.Message); }
        }
        // role baseline: raw mean rating by role in the K1ck export (Rifler 1.087 = 0): IGL -0.031, Support -0.042, AWPer +0.022, Lurker +0.035. A player is judged against his own role.
        public static string RoleOf(object pl)
        {
            try { if (Convert.ToBoolean(Prop(pl, "IsIGL"))) return "igl"; string m = Convert.ToString(Prop(pl, "MainRole")), s2 = Convert.ToString(Prop(pl, "SecondaryRole"));
                  if (m != null && m.IndexOf("AWP", StringComparison.OrdinalIgnoreCase) >= 0) return "awper"; if (s2 != null && s2.IndexOf("Lurk", StringComparison.OrdinalIgnoreCase) >= 0) return "lurker"; if (s2 != null && s2.IndexOf("Support", StringComparison.OrdinalIgnoreCase) >= 0) return "support"; }
            catch { }
            return "rifler";
        }
        // z-score inside the role, rescaled to the global distribution (1.087 +- 0.134): an IGL/Support is judged against IGLs/Supports. Means/sds: elite events, K1ck export.
        static float RoleAdj(float rating, string r) { if (!Th.Has("role_mean_" + r)) return rating; return 1.087f + (rating - Th.G("role_mean_" + r)) / Math.Max(0.05f, Th.G("role_sd_" + r)) * 0.134f; }
        static float Rate(Acc a) { float r = a.Rounds; float kpr = a.K / r, dpr = a.D / r, apr = a.A / r, imp = 2.13f * kpr + 0.42f * apr - 0.41f; return 0.0073f * 100f * a.Kast / r + 0.3591f * kpr - 0.5329f * dpr + 0.2372f * imp + 0.0032f * a.Dmg / r + 0.1587f; }
        public static string GroupOf(int tier) { return tier == 0 || tier == 2 ? "elite" : tier == 1 ? "t2" : "t4"; }   // game enum: T1=0, T2=1, Major=2, T3=3, T4=4
        static int Season(DateTime d) { return d.Month >= 8 ? d.Year : d.Year - 1; }   // season = Aug-Jul
        // called once per game day (from StepPre): finish events idle for 10+ days, then test the 3-events rule for the players involved
        public static void Evaluate(DateTime today, int day)
        {
            if (day == lastEval || !Plugin.UsePrimes.Value || !Plugin.Apply.Value) return; Primes.Ensure(); int prev = lastEval; lastEval = day;
            try { if (prev != int.MinValue) foreach (var id in Primes.Expired(prev, day)) { var paths = AccessTools.Field(Core.Path, "_paths").GetValue(null); lock (paths) { paths.GetType().GetMethod("Remove", new[] { typeof(string) })?.Invoke(paths, new object[] { id }); } Plugin.I.Log.LogInfo("growthv2: prime ended for " + id + " - arc re-anchored"); } } catch { }
            try
            {
                float minMaps = Th.Has("prime_min_maps") ? Th.G("prime_min_maps") : 6f, carry = Th.Has("prime_carry") ? Th.G("prime_carry") : 0.10f; int need = (int)(Th.Has("prime_events") ? Th.G("prime_events") : 3f);
                lock (A)
                {
                    var done = new List<Acc>(); foreach (var a in A.Values) if (!a.Done && (today - a.Last).TotalDays >= 10) { a.Done = true; a.Rating = a.Maps >= minMaps ? RoleAdj(Rate(a), a.Role) : 0f; done.Add(a); }
                    if (done.Count == 0) { if (dirty) Store(); return; }
                    foreach (var g in done.GroupBy(x => x.Tour + "|" + x.Team))
                    {
                        var list = g.Where(x => x.Rating > 0).ToList(); if (list.Count == 0) continue; float mean = list.Average(x => x.Rating);
                        foreach (var a in list)
                        {
                            string sk = a.Team + "|" + a.Id; Standout.TryGetValue(sk, out var run); Standout[sk] = Streak(run, a.Rating - mean, a.Rating, Th.G("acad_ask_rating"));
                            string grp = GroupOf(a.Tier); float thr = grp == "elite" ? (Th.Has("prime_thr_elite") ? Th.G("prime_thr_elite") : 1.23f) : grp == "t2" ? (Th.Has("prime_thr_t2") ? Th.G("prime_thr_t2") : 1.32f) : (Th.Has("prime_thr_t4") ? Th.G("prime_thr_t4") : 1.36f);
                            if (a.Rating < thr || a.Rating - mean < carry) continue;
                            string qk = a.Id + "|" + grp; if (!Qual.TryGetValue(qk, out var q)) Qual[qk] = q = new List<float>(); var qd = QualDay.TryGetValue(qk, out var ql) ? ql : (QualDay[qk] = new List<DateTime>());
                            // window: events of the same season (Aug-Jul)
                            for (int z = qd.Count - 1; z >= 0; z--) if (Season(qd[z]) != Season(a.Last)) { qd.RemoveAt(z); q.RemoveAt(z); }
                            q.Add(a.Rating); qd.Add(a.Last);
                            if (q.Count < need) continue;
                            // a tier 2 prime is a lift towards tier 1: not for a team that played a T1 event or Major in the last year
                            if (grp == "t2" && EliteSeen.TryGetValue(a.Team, out var seen) && (today - seen).TotalDays <= 365) continue;
                            float avg = q.Average(); float bonus; int years;
                            if (grp == "elite") { bonus = Th.Has("prime_bonus_elite") ? Th.G("prime_bonus_elite") : 0.5f; years = avg >= 1.32f ? 3 : avg >= 1.27f ? 2 : 1; if (a.Stars >= 4.45f) bonus = 0f; else if (a.Stars >= 3.95f) bonus *= 0.5f; }
                            else if (grp == "t2") { bonus = Th.Has("prime_bonus_t2") ? Th.G("prime_bonus_t2") : 0.50f; years = 2; }
                            else { bonus = Th.Has("prime_bonus_t4") ? Th.G("prime_bonus_t4") : 0.35f; years = 2; }
                            if (grp != "elite") bonus = P.LowTierBonus(P.PaStars(a.Id, P.Drawn(a.Id)), bonus);
                            if (bonus > 0f && Primes.TryGrant(a.Id, a.Nick, grp, bonus, years, day))
                            {
                                Granted++; q.Clear(); qd.Clear(); Plugin.I.Log.LogInfo("growthv2: PRIME " + a.Last.ToString("yyyy-MM-dd") + " " + a.Nick + " (tier " + a.Tier + ", role " + a.Role + ", " + grp + ", +" + bonus.ToString("0.00") + " stars, " + years + "y, avg rating " + avg.ToString("0.00") + ")");
                                try { var paths = AccessTools.Field(Core.Path, "_paths").GetValue(null); lock (paths) { paths.GetType().GetMethod("Remove", new[] { typeof(string) })?.Invoke(paths, new object[] { a.Id }); } } catch { }   // next weekly step draws a fresh arc (forced riser, see DrawPost)
                            }
                        }
                    }
                    var old = A.Where(kv => kv.Value.Done).Select(kv => kv.Key).ToList(); foreach (var k in old) A.Remove(k);
                    Store();
                }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: ledger eval - " + e.Message); }
        }
    }


    // ---- Newgen seasons + staff intake (game hooks, installed once; every switch is off until growthv2-theta.txt turns it on) --------
    // The game owes births as retirements happen and hands them out daily (PlayerGeneration.ChecForCreateEvent -> RetirementRoll.TakeBirthsOwed);
    // the mod turned that into ~1.1 births a day. Here the daily trickle becomes season intakes (FACEIT-style): gen_seasons batches a year, gen_per_year in total.
    // RetirementRoll.RollStaffOutcome decides whether a retiring player becomes a Coach/Analyst; this gates it by aptitude and a yearly cap so the free-staff pool stops growing.
    public static class Gen
    {
        static bool on, capSet; public static DateTime Last; static int lastKey = int.MinValue, pending, convYear = -1, convCount, slot = -2;
        static string F { get { return Path.Combine(Plugin.StateDir, "growthv2-gen-" + slot + ".txt"); } }
        public static void Forget() { slot = -2; Last = default; }
        public static void Install(Harmony h)
        {
            if (on) return; on = true;
            try
            {
                var rr = GT.Get("RetirementRoll"); if (rr == null) { Plugin.I.Log.LogWarning("growthv2: RetirementRoll not found - gen hooks off"); return; }
                bool b1 = false, b2 = false;
                var m = AccessTools.Method(rr, "TakeBirthsOwed"); if (m != null) try { h.Patch(m, null, new HarmonyMethod(typeof(Gen).GetMethod(nameof(BirthsPost))) { priority = Priority.Last }); b1 = true; } catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: births hook failed - " + e.GetType().Name + ": " + e.Message); }
                // RollStaffOutcome (enum result) cannot be patched by the IL2CPP patcher; SpawnStaffFromPlan(DataPlayer) is void: a prefix that skips the spawn does the same job
                var m3 = AccessTools.Method(rr, "SpawnStaffFromPlan");
                if (m3 != null) try { h.Patch(m3, new HarmonyMethod(typeof(Gen).GetMethod(nameof(SpawnPre))) { priority = Priority.First }); b2 = true; Plugin.I.Log.LogInfo("growthv2: staff gate via SpawnStaffFromPlan prefix"); } catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: SpawnStaffFromPlan hook failed - " + e.GetType().Name + ": " + e.Message); }
                var m2 = b2 ? null : AccessTools.Method(rr, "RollStaffOutcome");
                if (m2 != null) foreach (var variant in new[] { nameof(StaffPost), nameof(StaffPostInt), nameof(StaffPostPre) })
                {   // the enum result is awkward for the IL2CPP patcher: typed postfix, then int postfix, then a prefix that skips the original
                    try { var hm = new HarmonyMethod(typeof(Gen).GetMethod(variant)) { priority = Priority.Last }; if (variant == nameof(StaffPostPre)) h.Patch(m2, hm); else h.Patch(m2, null, hm); b2 = true; Plugin.I.Log.LogInfo("growthv2: staff-outcome hook via " + variant); break; }
                    catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: staff-outcome hook (" + variant + ") failed - " + e.GetType().Name + ": " + e.Message); }
                }
                Plugin.I.Log.LogInfo("growthv2: gen hooks (births " + b1 + ", staff outcome " + b2 + ")");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: gen hooks failed - " + e.Message); }
        }
        static bool probed;
        // one-off discovery for the staff pruning: what the staff container offers (base types, remove/delete/clear methods) and what a staff member exposes
        public static void Probe()
        {
            if (probed) return; probed = true;
            try
            {
                foreach (var tn in new[] { "DataStaffs", "DataStaff" })
                {
                    var t = GT.Get(tn); if (t == null) { Plugin.I.Log.LogInfo("growthv2: probe - " + tn + " not found"); continue; }
                    var chain = new List<string>(); for (var b = t; b != null && chain.Count < 8; b = b.BaseType) chain.Add(b.Name);
                    var ms = t.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.FlattenHierarchy).Where(m => System.Text.RegularExpressions.Regex.IsMatch(m.Name, "Remove|Delete|Clear|Unregister|Destroy|Fire|Release|Retire")).Select(m => (m.IsStatic ? "static " : "") + m.DeclaringType.Name + "." + m.Name + "(" + string.Join(",", m.GetParameters().Select(x => x.ParameterType.Name)) + ")").Distinct().Take(25);
                    Plugin.I.Log.LogInfo("growthv2: probe " + tn + " : " + string.Join(" > ", chain) + " | " + string.Join("; ", ms));
                    if (tn == "DataStaff") Plugin.I.Log.LogInfo("growthv2: probe DataStaff props: " + string.Join(",", t.GetProperties().Select(x => x.Name).Take(60)));
                }
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: probe failed - " + e.Message); }
        }
        // ---- staff pruning: free-agent staff unemployed for staff_prune_days and rated below the employed 25th percentile are removed (DataStaffs.Remove), employed-median rated staff are protected
        static int lastPruneYear = -1;
        static string FreeF { get { return Path.Combine(Plugin.StateDir, "growthv2-free-" + slot + ".tsv"); } } static readonly Dictionary<string, int> FreeSince = new Dictionary<string, int>();
        public static void Tick(DateTime today)
        {
            try
            {
                if (!Sw("staff_prune")) return; int d = (int)(today - new DateTime(2000, 1, 1)).TotalDays;
                LoadSlot(); if (today.Month != 1 || today.Day > 7 || today.Year == lastPruneYear) return; lastPruneYear = today.Year;
                var dst = GT.Get("DataStaffs"); var gl = AccessTools.Method(dst, "GetListByRole"); var rt = gl.GetParameters()[0].ParameterType;
                var all = new List<object>(); foreach (var nm in Enum.GetNames(rt)) { var lst = gl.Invoke(null, new object[] { Enum.Parse(rt, nm) }); if (lst == null) continue; int n = Convert.ToInt32(lst.GetType().GetProperty("Count").GetValue(lst)); var gi = lst.GetType().GetMethod("get_Item"); for (int i = 0; i < n; i++) all.Add(gi.Invoke(lst, new object[] { i })); }
                var employed = new List<float>(); var free = new List<(string id, float r, object o)>();
                foreach (var o in all) { string id = Convert.ToString(o.GetType().GetProperty("Id").GetValue(o)); string tm = Convert.ToString(o.GetType().GetProperty("TeamId")?.GetValue(o)); float r = Ctx.Num(o, "Rating"); if (float.IsNaN(r)) continue;
                                          if (string.IsNullOrEmpty(tm)) free.Add((id, r, o)); else employed.Add(r); }
                if (employed.Count < 100) { Plugin.I.Log.LogInfo("growthv2: prune skipped - only " + employed.Count + " employed staff seen"); return; }
                employed.Sort(); float p25 = employed[employed.Count / 4], med = employed[employed.Count / 2]; int old = (int)Th.G("staff_prune_days"), max = (int)Th.G("staff_prune_max"), cap = Th.Has("staff_free_max") ? (int)Th.G("staff_free_max") : 1500, removed = 0, seeded = 0;
                var rm = dst.GetMethod("Remove", BindingFlags.Public | BindingFlags.Static | BindingFlags.FlattenHierarchy, null, new[] { typeof(string) }, null);
                foreach (var f in free.OrderBy(x => x.r))
                {
                    if (!FreeSince.TryGetValue(f.id, out int since)) { FreeSince[f.id] = since = d; seeded++; }
                    if (removed >= max || rm == null || free.Count - removed <= cap || d - since < old) continue;
                    rm.Invoke(null, new object[] { f.id }); removed++;
                }
                var ids = new HashSet<string>(free.Select(x => x.id)); foreach (var k in FreeSince.Keys.Where(k => !ids.Contains(k)).ToList()) FreeSince.Remove(k);
                try { File.WriteAllLines(FreeF, new[] { "year\t" + lastPruneYear }.Concat(FreeSince.Select(kv => kv.Key + "\t" + kv.Value))); } catch { }
                Plugin.I.Log.LogInfo("growthv2: staff prune - " + all.Count + " staff, " + employed.Count + " employed (rating p25 " + p25.ToString("0.0") + ", median " + med.ToString("0.0") + "), " + free.Count + " free; removed " + removed + ", newly tracked " + seeded);
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: staff prune - " + e.GetType().Name + ": " + e.Message); }
        }
        static bool Sw(string k) { return Plugin.Apply.Value && Th.Has(k) && Th.G(k) > 0.5f; }
        static void LoadSlot()
        {
            int s = -1; try { s = Convert.ToInt32(AccessTools.Method(Core.Growth, "Slot").Invoke(null, null)); } catch { }
            if (s == slot) return; slot = s; lastKey = int.MinValue; pending = 0; convYear = -1; convCount = 0; lastPruneYear = -1; FreeSince.Clear();
            try { if (File.Exists(FreeF)) foreach (var l in File.ReadAllLines(FreeF)) { var f = l.Split('\t'); if (f.Length == 2 && int.TryParse(f[1], out var v)) { if (f[0] == "year") lastPruneYear = v; else FreeSince[f[0]] = v; } } } catch { }
            try { if (File.Exists(F)) { var t = File.ReadAllText(F).Split(' '); lastKey = int.Parse(t[0]); convYear = int.Parse(t[1]); convCount = int.Parse(t[2]); } } catch { }
        }
        static void Save() { try { File.WriteAllText(F, lastKey + " " + convYear + " " + convCount); } catch { } }
        static void RaiseCap()
        {
            if (capSet) return; try { var t = GT.Get("PlayerGeneration"); var inst = t.GetProperty("Instance").GetValue(null); if (inst == null) return;
                  var pr = t.GetProperty("MaxBirthsPerDay"); pr.SetValue(inst, Convert.ChangeType((int)Th.G("gen_max_day"), pr.PropertyType)); capSet = true; Plugin.I.Log.LogInfo("growthv2: MaxBirthsPerDay raised to " + (int)Th.G("gen_max_day")); } catch { }
        }
        public static void BirthsPost(ref int __result)
        {
            try
            {
                if (!Sw("gen_on") || Last == default) return; LoadSlot();
                int seasons = Th.Has("gen_seasons") ? Math.Max(1, (int)Th.G("gen_seasons")) : 4; int key = Last.Year * seasons + (Last.DayOfYear - 1) * seasons / 366;
                if (lastKey == int.MinValue) { lastKey = key; Save(); }
                else if (key > lastKey)
                {
                    lastKey = key; uint h = 2166136261; foreach (char c in "gen" + key) { h ^= c; h *= 16777619; } float j = 0.9f + 0.2f * (((h >> 8) & 0xFFFF) / 65535f);
                    pending += (int)Math.Round(Th.G("gen_per_year") / seasons * j); Save(); Plugin.I.Log.LogInfo("growthv2: season intake " + key + " - " + pending + " newgens");
                }
                RaiseCap(); __result = pending; pending = 0;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: BirthsPost - " + e.Message); }
        }
        // retired players only become staff if they have the aptitude (Tactic, Leader, Teamwork) and the yearly quota is not used up
        // decision: may this retiring player become staff? true = leave the game's outcome, false = force "None"
        static bool StaffAllowed(object pl)
        {
            if (!Sw("staff_gate") || Last == default) return true; LoadSlot();
            if (convYear != Last.Year) { convYear = Last.Year; convCount = 0; }
            float ap = (Ctx.Attr(pl, 7) + Ctx.Attr(pl, 8) + Ctx.Attr(pl, 9)) / 3f; string id = Convert.ToString(pl.GetType().GetProperty("Id")?.GetValue(pl));
            uint h = 2166136261; foreach (char c in id + "|staff") { h ^= c; h *= 16777619; } float u = ((h >> 8) & 0xFFFF) / 65535f;
            float pr = Clamp01((ap - Th.G("staff_ap_lo")) / Math.Max(0.5f, Th.G("staff_ap_hi") - Th.G("staff_ap_lo")));
            uint h2 = 2166136261; foreach (char c in id + "|late") { h2 ^= c; h2 *= 16777619; } bool late = ((h2 >> 8) & 0xFFFF) / 65535f < (Th.Has("staff_late") ? Th.G("staff_late") : 0f);   // an unremarkable player who turns out a top coach (the Siddee case)
            if (!late && (convCount >= (int)Th.G("staff_conv_max") || u >= pr)) return false;
            convCount++; Save(); return true;
        }
        static int gateLog; public static bool SpawnPre(object __0)
        {   // false = the game does not create the staff member
            try { if (!StaffAllowed(__0)) { if (__0 is DataPlayer dp) dp.RetirementStaffPlan = RetirementStaffOutcome.None; if (gateLog++ < 10) Plugin.I.Log.LogInfo("growthv2: staff gate - retiree not converted (" + convCount + " converted so far this year)"); return false; } } catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: SpawnPre - " + e.Message); }
            return true;
        }
        public static void StaffPost(DataPlayer __0, ref RetirementStaffOutcome __result)
        {
            try { if (__result != RetirementStaffOutcome.Coach && __result != RetirementStaffOutcome.Analyst) return; if (!StaffAllowed(__0)) __result = RetirementStaffOutcome.None; }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: StaffPost - " + e.Message); }
        }
        public static void StaffPostInt(object __0, ref int __result)
        {
            try { string nm = ((RetirementStaffOutcome)__result).ToString(); if (nm != "Coach" && nm != "Analyst") return; if (!StaffAllowed(__0)) __result = (int)RetirementStaffOutcome.None; }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: StaffPostInt - " + e.Message); }
        }
        public static bool StaffPostPre(object __0, ref RetirementStaffOutcome __result)
        {   // prefix variant: decides before the game rolls; a refusal returns None and skips the roll
            try { if (!Sw("staff_gate")) return true; if (!StaffAllowed(__0)) { __result = RetirementStaffOutcome.None; return false; } } catch { } return true;
        }
        static float Clamp01(float x) { return Math.Max(0f, Math.Min(1f, x)); }
    }

    // Natural fitness: hidden 1-20, set once per player and stored. It moves the age at which age-related loss starts and caps how much can be lost a year.
    // Existing players: ranked against players of the same age (physicals 70% + Productivity 30%) +-2 random. Newgens: random 1-20, up to +2 for above-median physicals.
    public static class Fit
    {
        static readonly Dictionary<string, int> Nf = new Dictionary<string, int>(); static HashSet<string> Base; static readonly Dictionary<int, float[]> Ages = new Dictionary<int, float[]>();
        static int slot = -2; static string path;
        public static void Forget() { slot = -2; }
        static float U(string s) { uint h = 2166136261; foreach (char c in s) { h ^= c; h *= 16777619; } h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; return (h >> 8) / 16777216f; }
        static void Init()
        {
            if (Base != null) return; Base = new HashSet<string>(); string dir = Path.GetDirectoryName(typeof(Fit).Assembly.Location);
            string b = Path.Combine(dir, "growthv2-baseids.txt"), a = Path.Combine(dir, "growthv2-nf-ages.tsv");
            if (File.Exists(b)) foreach (var l in File.ReadAllLines(b)) Base.Add(l);
            if (File.Exists(a)) foreach (var l in File.ReadAllLines(a)) { var f = l.Split('\t'); if (f.Length == 4) Ages[int.Parse(f[0])] = new[] { P.F(f[1]), P.F(f[2]), P.F(f[3]) }; }
            if (Base.Count == 0 || Ages.Count == 0) Plugin.I.Log.LogWarning("growthv2: natural fitness data files missing - newgen quota off");
        }
        public static bool Newgen(string id) { Init(); return Base.Count > 0 && !string.IsNullOrEmpty(id) && !Base.Contains(id); }
        // potential floor for a slice of the newgens (stars), 0 = none
        public static float NewgenPa(string id)
        {
            if (!Newgen(id) || !Th.Has("pa_q_top")) return 0f;
            float u = U(id + "|pa"), v = U(id + "|pa2"), top = Th.G("pa_q_top"), hi = Th.G("pa_q_high");
            return u < top ? 4.5f + 0.3f * v : u < top + hi ? 4.0f + 0.5f * v : 0f;
        }
        public static int Of(object p, string id) { lock (Nf) return Get(p, id); }
        public static float AimFactor(object p)
        {
            try { if (!Plugin.Apply.Value || p == null) return 1f; string id = Convert.ToString(p.GetType().GetProperty("Id")?.GetValue(p)); if (string.IsNullOrEmpty(id)) return 1f;
                  return Th.G("aim_drain") * Math.Max(0.4f, Math.Min(1.6f, 1f - Th.G("aim_drain_nf") * (Of(p, id) - 10))); }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: aim drain - " + e.Message); return 1f; }
        }
        static int Get(object p, string id)
        {
            int s = -1; try { s = Convert.ToInt32(AccessTools.Method(Core.Growth, "Slot").Invoke(null, null)); } catch { }
            if (s != slot) { slot = s; Nf.Clear(); path = Path.Combine(Plugin.StateDir, "growthv2-nf-" + slot + ".tsv"); if (File.Exists(path)) foreach (var l in File.ReadAllLines(path)) { var f = l.Split('\t'); if (f.Length == 2 && int.TryParse(f[1], out var v)) Nf[f[0]] = v; } }
            if (Nf.TryGetValue(id, out int n)) return n;
            Init(); float age = Ctx.Num(p, "Age"), a = Ctx.Attr(p, 17), b = Ctx.Attr(p, 18), c = Ctx.Attr(p, 19), pro = Ctx.Attr(p, 12);
            float phys = Math.Max(Math.Min(a, b), Math.Min(Math.Max(a, b), c)); float x;
            if (float.IsNaN(age) || float.IsNaN(phys) || !Peers(age, Ctx.Num(p, "Rating") / 4f, out var g)) return 10;
            if (Base.Contains(id)) { float z = (0.7f * phys + 0.3f * pro - g[0]) / Math.Max(0.5f, g[1]); float pct = 1f / (1f + (float)Math.Exp(-1.7f * z)); x = 4f + 14f * pct + 4f * U(id + "|nf") - 2f; }
            else x = 1f + 19f * U(id + "|nf") + 2f * Math.Max(0f, Math.Min(1f, (phys - g[2]) / 4f));
            n = Math.Max(1, Math.Min(20, (int)Math.Round(x))); Nf[id] = n; try { File.AppendAllText(path, id + "\t" + n + "\n"); } catch { }
            return n;
        }
        // same age and similar level: comparing a pro with every player of his age would rate nearly all pros 17+
        static bool Peers(float age, float stars, out float[] g)
        {
            int ag = Math.Max(16, Math.Min(28, (int)age)), band = float.IsNaN(stars) || stars < 2.5f ? 0 : stars < 3.5f ? 1 : 2;
            for (int b = band; b >= 0; b--) if (Ages.TryGetValue(ag * 10 + b, out g)) return true; g = null; return false;
        }
        // scouting tell: one line in the mod's hidden-traits report, only for a fully scouted (or own, knowledge 100) player
        public static void HookReport(Harmony h, System.Reflection.Assembly a)
        {
            try { var m = AccessTools.Method(a.GetType("HiddenTraits"), "Said"); if (m == null) { Plugin.I.Log.LogWarning("growthv2: HiddenTraits.Said not found - no scouting tell"); return; } h.Patch(m, null, new HarmonyMethod(typeof(Fit).GetMethod(nameof(SaidPost)))); Plugin.I.Log.LogInfo("growthv2: scouting tell hooked"); }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: scouting tell hook failed - " + e.Message); }
        }
        static int told;
        public static void SaidPost(object __0, int __2, object __result)
        {
            try
            {
                if (__0 == null || __result == null || (__2 >= 0 && __2 < 100)) return;
                string id = Convert.ToString(__0.GetType().GetProperty("Id")?.GetValue(__0)); int nf; lock (Nf) nf = Get(__0, id);
                string t = nf >= 17 ? "Looks after himself; should stay at the top well into his 30s" : nf >= 13 ? "Should age well" : nf <= 4 ? "Likely to fade early" : nf <= 7 ? "Some doubts about how long he can keep this level" : null;
                if (t == null) return; var et = __result.GetType().GetGenericArguments()[0];
                __result.GetType().GetMethod("Add").Invoke(__result, new[] { Activator.CreateInstance(et, t, nf >= 13, -2) });
                if (told++ == 0) Plugin.I.Log.LogInfo("growthv2: scouting tell shown for " + id);
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: tell - " + e.Message); }
        }
    }

    public static class Apex
    {
        static readonly Dictionary<string, float> S = new Dictionary<string, float>();
        // growthv2-apex.txt: "id=stars" fixes a player's potential (curated from HLTV); a bare "id" exempts him from the PA tail compression
        public static void Load(string f) { if (File.Exists(f)) foreach (var l in File.ReadAllLines(f)) { var t = l.Trim(); if (t == "" || t.StartsWith("#")) continue; var kv = t.Split('='); S[kv[0].Trim()] = kv.Length > 1 ? P.F(kv[1].Trim()) : float.NaN; } }
        public static bool Has(string id) { return S.ContainsKey(id); }
        public static bool TryPa(string id, out float pa) { return S.TryGetValue(id, out pa) && !float.IsNaN(pa); }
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
        static readonly Dictionary<string, float> LastStars = new Dictionary<string, float>();
        public static void Forget() { lock (LastStars) LastStars.Clear(); lock (V2Arcs) V2Arcs.Clear(); lock (LastTeam) LastTeam.Clear(); }
        static string Bare(string id) { return id != null && id.EndsWith("|g") ? id.Substring(0, id.Length - 2) : id; }
        // stars. fix >= 0: curated value. apex = exempt from tail compression.
        public static float PaCalc(float drawn, float fix, bool apex, float floor, float bonus, float from, float slope, float ceil)
        {
            float pa = drawn;
            if (fix >= 0f) pa = fix; else if (!apex && ceil > 0f) { if (pa > from) pa = from + (pa - from) * slope; pa = Math.Min(pa, ceil); }
            pa = Math.Max(pa, floor); if (bonus > 0f) pa = Math.Max(pa, Math.Max(drawn, floor) + bonus);
            return Math.Min(5f, pa);
        }
        public static float PaStars(string id, float drawn)
        {
            float fix = Apex.TryPa(id, out var f) ? f : -1f;
            return PaCalc(drawn, fix, Apex.Has(id), Fit.NewgenPa(id), Primes.ActiveBonus(id, Primes.Today), Th.G("pa_comp_from"), Th.G("pa_comp_slope"), Th.Has("pa_ceiling") ? Th.G("pa_ceiling") : 0f);
        }
        public static float Drawn(string id)
        {   // the potential drawn for the player, in stars; -1 when unknown
            try { var plans = AccessTools.Field(Core.Growth, "_plans").GetValue(null); var item = plans.GetType().GetMethod("get_Item").Invoke(plans, new object[] { id });
                  float d = Convert.ToSingle(item.GetType().GetField("PotDrawn").GetValue(item)); return d < 0f ? -1f : d / 4f; }
            catch { return -1f; }
        }
        // a lower-tier prime is worth half to a player whose potential is already 4.5 stars or more
        public static float LowTierBonus(float potential, float bonus) { return potential >= 4.5f ? bonus * 0.5f : bonus; }
        public static void PotOfPost(ref float __result, object pl, string id)
        {
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("room_cap") || pl == null) return;
                float drawn = Convert.ToSingle(pl.GetType().GetField("PotDrawn").GetValue(pl)) / 4f; if (drawn < 0f) return;
                string pid = Bare(id); float cur; lock (LastStars) if (!LastStars.TryGetValue(pid, out cur)) cur = 0f;
                float pa = PaStars(pid, drawn) * 4f;
                // never below the rating he already has; a player not stepped yet this session is only ever raised
                __result = cur > 0f || Apex.TryPa(pid, out _) ? Math.Max(pa, Math.Min(cur * 4f, __result)) : Math.Max(pa, __result);
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: PotOfPost - " + e.Message); }
        }

        // Leader mentoring: the mod's Leader growth ignores the staff (regression: coach Tactic / analyst Analysis coefficients ~0), so top teams do not breed leaders and the supply thins.
        // Here the best coach (Tactic) and best analyst (Analysis) of the player's team lift Leader towards his LeadCap: +lead_ment * S points a year at the best staff (S 0..1), IGL full, others half, up to age lead_age.
        static readonly Dictionary<string, KeyValuePair<int, float>> StaffQ = new Dictionary<string, KeyValuePair<int, float>>(); static int mentLogged;
        static object StaffOf(string roleName, string team)
        {
            var ds = GT.Get("DataStaffs"); var m = AccessTools.Method(ds, "GetByRoleAndTeam"); var rt = m.GetParameters()[0].ParameterType;
            var nm = Enum.GetNames(rt).FirstOrDefault(n => n.IndexOf(roleName, StringComparison.OrdinalIgnoreCase) >= 0); if (nm == null) return null;
            return m.Invoke(null, new object[] { Enum.Parse(rt, nm), team });
        }
        static float StaffAttr(object staff, string attr)
        {
            if (staff == null) return float.NaN; var m = staff.GetType().GetMethod("GetAttributeLevel"); if (m == null) return float.NaN; var at = m.GetParameters()[0].ParameterType;
            var nm = Enum.GetNames(at).FirstOrDefault(n => string.Equals(n, attr, StringComparison.OrdinalIgnoreCase)); if (nm == null) return float.NaN; return Convert.ToSingle(m.Invoke(staff, new object[] { Enum.Parse(at, nm) }));
        }
        static float TeamQ(string team)
        {
            int day = Primes.Today; lock (StaffQ) { if (StaffQ.TryGetValue(team, out var c) && c.Key == day) return c.Value; }
            float tac = StaffAttr(StaffOf("Coach", team), "Tactic"), ana = StaffAttr(StaffOf("Analyst", team), "Analysis"); float q = 0f;
            if (!float.IsNaN(tac)) q += 0.5f * Clamp((tac - 8f) / 12f, 0f, 1f); if (!float.IsNaN(ana)) q += 0.5f * Clamp((ana - 12f) / 8f, 0f, 1f);
            if (mentLogged++ < 4) Plugin.I.Log.LogInfo("growthv2: mentoring staff of " + team + ": coach Tactic " + tac + ", analyst Analysis " + ana + " -> S " + q.ToString("0.00"));
            lock (StaffQ) StaffQ[team] = new KeyValuePair<int, float>(day, q); return q;
        }
        static void Mentor(object p, string id)
        {
            try
            {
                if (!Th.Has("lead_ment") || Th.G("lead_ment") <= 0f) return; float age = Ctx.Num(p, "Age"); if (float.IsNaN(age) || age > Th.G("lead_age")) return;
                string team = Convert.ToString(p.GetType().GetProperty("TeamId")?.GetValue(p)); if (string.IsNullOrEmpty(team)) return;
                float L = Ctx.Attr(p, 8); if (float.IsNaN(L)) return; float cap = 0f;
                try { var gt = Core.Growth; var plans = AccessTools.Field(gt, "_plans").GetValue(null); var item = plans.GetType().GetMethod("get_Item").Invoke(plans, new object[] { id }); cap = Convert.ToSingle(item.GetType().GetField("LeadCap").GetValue(item)); } catch { }
                if (cap <= L + 0.05f) return; bool igl = false; try { igl = Convert.ToBoolean(p.GetType().GetProperty("IsIGL").GetValue(p)); } catch { }
                float gain = Th.G("lead_ment") * TeamQ(team) * Clamp((cap - L) / 4f, 0f, 1f) * (igl ? 1f : Th.Has("lead_other") ? Th.G("lead_other") : 0.5f) * 7f / 365f; if (gain <= 0f) return;
                SetAttr(p, 8, Math.Min(cap, L + gain));
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: Mentor - " + e.Message); }
        }
        public static void StepPost(object p, DateTime today)
        {
            try { if (Plugin.Apply.Value && p != null) { string pid = Convert.ToString(p.GetType().GetProperty("Id")?.GetValue(p)); if (!string.IsNullOrEmpty(pid)) Mentor(p, pid); } } catch { }
        }
        static readonly Dictionary<string, string> LastTeam = new Dictionary<string, string>();
        // a prospect who changes organisation gets a fresh arc (a stall in a bad org must be able to end, and a good move must be able to start a rise)
        static void MoveRedraw(object p)
        {
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("redraw_move") || Th.G("redraw_move") < 0.5f) return;
                string id = Convert.ToString(p.GetType().GetProperty("Id")?.GetValue(p)), tm = Convert.ToString(p.GetType().GetProperty("TeamId")?.GetValue(p)) ?? ""; if (string.IsNullOrEmpty(id)) return;
                float age = Ctx.Num(p, "Age");
                lock (LastTeam) { if (LastTeam.TryGetValue(id, out var old) && old != tm && !float.IsNaN(age) && age <= Th.G("redraw_age"))
                    { var paths = AccessTools.Field(Core.Path, "_paths").GetValue(null); lock (paths) { paths.GetType().GetMethod("Remove", new[] { typeof(string) })?.Invoke(paths, new object[] { id }); } }
                  LastTeam[id] = tm; }
            }
            catch { }
        }
        public static void StepPre(object p, DateTime today, MethodBase __originalMethod)
        {
            if (Gen.Last != default && today < Gen.Last.AddDays(-7)) State.Reset();   // an earlier save was loaded
            try { string sid = Convert.ToString(p.GetType().GetProperty("Id")?.GetValue(p)); float st = Ctx.Num(p, "Rating") / 4f; if (!string.IsNullOrEmpty(sid) && !float.IsNaN(st)) lock (LastStars) LastStars[sid] = st; } catch { }
            Ctx.User = p; MoveRedraw(p); Gen.Last = today; Gen.Probe(); Gen.Tick(today); Ctx.Asm = __originalMethod?.DeclaringType?.Assembly; Ctx.Day = today; Ledger.Evaluate(today, Primes.Today);
        }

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
        public static void SetAttr(object p, int idx, float value)
        {
            var at = p.GetType().GetProperty("Attributes").GetValue(p); var sv = at.GetType().GetMethods().First(m => m.Name == "SetValue" && m.GetParameters().Length == 4); var ps = sv.GetParameters();
            var a0 = ps[0].ParameterType.IsEnum ? Enum.ToObject(ps[0].ParameterType, idx) : Convert.ChangeType(idx, ps[0].ParameterType);
            sv.Invoke(at, new object[] { a0, Convert.ChangeType(value, ps[1].ParameterType), Convert.ChangeType(true, ps[2].ParameterType), Convert.ChangeType(true, ps[3].ParameterType) });
        }
        static float Exp(double x) { return (float)Math.Exp(x); }
        static float Clamp(float x, float lo, float hi) { return Math.Max(lo, Math.Min(hi, x)); }
        // shared per-player inputs: playing time (maps per year), determination, ambition, coaching, environment
        static bool Inputs(object user, string id, float coachQ, float job, object day, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr)
        {
            pt = det = amb = co = ev = 0.5f; mapsYr = 0f;
            float prod = Ctx.Attr(user, 12), loy = Ctx.Attr(user, 14); det = Clamp(prod / 20f, 0f, 1f); amb = Ambition(id, prod, loy);
            try { var gt = Core.Growth; var dn = AccessTools.Method(gt, "DayNo").Invoke(null, new object[] { day });
                  mapsYr = Convert.ToSingle(AccessTools.Method(gt, "Maps90").Invoke(null, new[] { user, dn })) * 4f; } catch { }
            // tier-5 ladder: an orgless player grinds ladder/open matches the game does not simulate -> synthetic playing time (maps a year), only if it is switched on
            try { if (Th.Has("ladder_maps") && Th.G("ladder_maps") > 0f && string.IsNullOrEmpty(Convert.ToString(user.GetType().GetProperty("TeamId")?.GetValue(user)))) mapsYr = Math.Max(mapsYr, Th.G("ladder_maps") * (0.7f + 0.6f * det)); } catch { }
            pt = 1f - Exp(-mapsYr / 70f); co = Clamp(0.5f + 0.5f * coachQ, 0f, 1f); ev = 1f / (1f + Exp(-(job + 0.3f) / 0.6f)); return true;
        }
        public static void TargetPre(object pl, string id, float age, DateTime today, ref float workClock, MethodBase __originalMethod)
        {
            Ctx.Asm = __originalMethod?.DeclaringType?.Assembly;   // arg 9 = the mod's playing-time factor (clock rate = 0.5 * arg9); replace it with the V2 clock rate
            try
            {
                if (!Plugin.Apply.Value) return; bool isV2; lock (V2Arcs) isV2 = V2Arcs.Contains(id); if (!isV2) return; var user = pl; string pid = Bare(id);
                Inputs(user, pid, 0f, 0f, today, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr);
                float speed = 0.75f + 0.5f * ((1f - Plugin.AmbW.Value) * det + Plugin.AmbW.Value * amb);
                float rate = (Th.G("te_base") + Th.G("te_slope") * (1f - Exp(-mapsYr / 70f))) * (0.85f + 0.3f * speed) * (1f + Th.G("te_prime") * (age > 19f && age <= 25f ? 1f : 0f)) * (1f + (Th.Has("prime_speed") && Primes.ActiveBonus(pid, Primes.Today) > 0f ? Th.G("prime_speed") : 0f));
                workClock = rate / 0.5f;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: TargetPre - " + e.Message); }
        }
        public static void DrawPost(object __result, string key, float age0, float R, MethodBase __originalMethod)
        {
            Ctx.Asm = __originalMethod?.DeclaringType?.Assembly;
            try
            {
                if (__result == null || Ctx.User == null) return;
                if (Ctx.SeenAsm.Add(Ctx.Asm?.GetHashCode() ?? 0)) Plugin.I.Log.LogInfo("growthv2: first arc drawn by core copy " + (Ctx.Asm?.GetHashCode() ?? 0) + " (Apply=" + Plugin.Apply.Value + ")");
                var rt = __result.GetType(); // key is "nick|birthdate"; plans, primes and fitness are filed under the player id
                string pid = Convert.ToString(Ctx.User.GetType().GetProperty("Id")?.GetValue(Ctx.User)); if (string.IsNullOrEmpty(pid)) return;
                string id = key != null && key.EndsWith("|g") ? pid + "|g" : pid; float age = age0, stars = R / 4f;
                float q0 = Convert.ToSingle(rt.GetField("Q").GetValue(__result)), job = 0f; try { job = Convert.ToSingle(rt.GetField("Job").GetValue(__result)); } catch { }
                Inputs(Ctx.User, pid, q0, job, Ctx.Day == default ? DateTime.Today : Ctx.Day, out float pt, out float det, out float amb, out float co, out float ev, out float mapsYr);
                float qq = 0.45f * pt + 0.30f * co + 0.25f * ev + Th.G("qshift"); float speed = 0.75f + 0.5f * ((1f - Plugin.AmbW.Value) * det + Plugin.AmbW.Value * amb);
                float drawn = Drawn(pid); float head = drawn < 0f ? 0.5f : Math.Max(0f, PaStars(pid, drawn) - stars);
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
                bool primed = Primes.ActiveBonus(pid, Primes.Today) > 0f; if (primed) newShape = 1;
                // stall: a prospect with room to grow, in a poor environment (playing time, coaching, club level), may stall: steady arc, slower growth, until the next redraw (a move)
                bool stalled = false;
                if (!primed && Th.Has("stall_max") && age <= Th.G("stall_age") && head >= Th.G("stall_head")) { float dq = q00 - q; float pSt = Th.G("stall_max") * Clamp((dq - Th.G("stall_t")) / 0.25f, 0f, 1f); uint h3 = 2166136261; foreach (char c in id + "|stall|" + Ctx.Counter) { h3 ^= c; h3 *= 16777619; } if (((h3 >> 8) & 0xFFFFFF) / 16777215f < pSt) { stalled = true; newShape = 0; } }
                // strength mixture: only a share s of arcs (by age band, damped for stars >= 3.3) get the V2 arc; the rest keep the mod's own arc
                float sBand = Th.Has("s_" + ab) ? Th.G("s_" + ab) : 1f; float eFrom = Th.Has("elite_from") ? Th.G("elite_from") : 3.3f, eTo = Th.Has("elite_to") ? Th.G("elite_to") : 4.5f, eDamp = Th.Has("elite_damp") ? Th.G("elite_damp") : 0.8f; float damp = 1f - eDamp * Clamp((stars - eFrom) / Math.Max(0.05f, eTo - eFrom), 0f, 1f); float sEff = sBand * damp;
                uint h2 = 2166136261; foreach (char c in id + "|mix|" + Ctx.Counter) { h2 ^= c; h2 *= 16777619; } float u2 = ((h2 >> 8) & 0xFFFFFF) / 16777215f;
                bool v2 = primed || u2 < sEff; lock (V2Arcs) { if (v2) V2Arcs.Add(id); else V2Arcs.Remove(id); }
                if (v2)
                {
                fShape.SetValue(__result, Convert.ChangeType(newShape, fShape.FieldType));
                SetF(rt, __result, "LogG", f => (stalled ? -Th.G("stall_lg") : 0f) + Math.Min(f + Th.G("speed_lg") * (float)Math.Log(speed) + Th.G("q_gain") * (q - q00), (Th.Has("logg_max") ? Th.G("logg_max") : 9f) + (primed && Th.Has("prime_logg_extra") ? Th.G("prime_logg_extra") : 0f)));
                SetF(rt, __result, "A", f => Math.Max(f, Th.G("A_min") + Th.G("A_amb") * (amb - 0.5f)));
                if (age <= Th.G("young_lim")) SetF(rt, __result, "Sl", f => f * Th.G("sl_young"));
                if (newShape == 1) SetF(rt, __result, "D", f => f * Th.G("d_mult"));
                SetF(rt, __result, "Q", f => Clamp((q - q00) / 0.25f, -1f, 1f));
                Ctx.Changed++;
                }
                // the few newgens drawn as future stars (pa_q_top/pa_q_high) really rise: potential alone does not speed an arc up
                if (Th.Has("star_logg") && age <= 21f && Fit.NewgenPa(pid) > 0f && PaStars(pid, drawn) - stars >= 0.4f) { fShape.SetValue(__result, Convert.ChangeType(1, fShape.FieldType)); SetF(rt, __result, "LogG", f => Math.Max(f, Th.G("star_logg"))); }
                // every arc: potential is a real limit (newgens: at least newgen_room, since half of them are drawn a potential at or below their rating), and natural fitness moves the start and steepness of the decline
                if (Th.Has("room_cap") && drawn >= 0f) { float slack = Th.Has("young_slack") && age <= Th.G("young_slack_age") ? Th.G("young_slack") : 0f; float top = PaStars(pid, drawn); if (Th.Has("newgen_room") && Fit.Newgen(pid)) top = Math.Max(top, Th.G("newgen_room")); float room = top - stars + slack; SetF(rt, __result, "Room", f => Math.Min(f, Math.Max(0.05f, room))); }
                if (Th.Has("nf_on") && Th.G("nf_on") > 0.5f)
                {
                    int d = Fit.Of(Ctx.User, pid) - 10;
                    SetF(rt, __result, "A", f => f + Th.G("nf_arc_a") * d);
                    SetF(rt, __result, "Sl", f => f * Clamp(1f - Th.G("nf_arc_sl") * d, 0.3f, 1.7f));
                }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: DrawPost - " + e.Message); }
        }
        static void SetF(Type t, object o, string n, Func<float, float> f) { var fi = t.GetField(n); if (fi == null) return; fi.SetValue(o, Convert.ChangeType(f(Convert.ToSingle(fi.GetValue(o))), fi.FieldType)); }
        static string Fmt(Dictionary<int, int> d) { var s = ""; for (int i = 0; i < 4; i++) s += (d.TryGetValue(i, out var v) ? v : 0) + (i < 3 ? "/" : ""); return s; }
    }

    // the mod rolls its per-save files back on load: drop everything held in memory so it is read again
    public static class State
    {
        public static void Reset() { Primes.Forget(); Fit.Forget(); Gen.Forget(); P.Forget(); AcademyAsk.Forget(); LoanPass.Forget(); Ctx.QBar = 0.6f; Ctx.QN = 0; }
    }

    public static class Checks
    {
        public static bool Run()
        {
            int x = 0, n = 0, days = 0; while (days < 100) { days++; n = Skip.Step(n + 1, 30, ref x); if (n >= 7) break; }
            return DebutPace.Weeks(1) == 1 && DebutPace.Weeks(7) == 1 && DebutPace.Weeks(30) == 5 && DebutPace.Weeks(900) == 6
                && Loans.MonthsLeft(10, 2026, 1, 15, 2026, 7, 15) == 4 && Loans.MonthsLeft(10, 2026, 1, 15, 2026, 7, 14) == 5 && Loans.MonthsLeft(3, 2026, 1, 1, 2027, 1, 1) == 1
                && days == 31 && FastForward.Next(true, 7, 28, 7, 150, 3f, true) == FastForward.Act.Click && FastForward.Next(true, 28, 28, 7, 150, 3f, true) == FastForward.Act.End
                && FastForward.Next(true, 7, 28, 3, 150, 3f, true) == FastForward.Act.End && FastForward.Next(true, 7, 28, 7, 150, 3f, false) == FastForward.Act.End && FastForward.Next(true, 7, 28, 7, 149, 3f, true) == FastForward.Act.Wait
                && SeasonCache.Limit(2, 1f, false) == 2 && SeasonCache.Limit(2, 1f, true) == 3 && SeasonCache.Limit(1, 2f, false) == 2 && Ledger.GroupOf(2) == "elite" && Ledger.GroupOf(1) == "t2" && Ledger.GroupOf(3) == "t4"
                && Math.Abs(P.PaCalc(5f, -1f, false, 0f, 0f, 4.3f, 0.5f, 4.7f) - 4.65f) < 0.001f && Math.Abs(P.PaCalc(3f, -1f, false, 0f, 0.5f, 4.3f, 0.5f, 4.7f) - 3.5f) < 0.001f
                && Math.Abs(P.PaCalc(3f, 4.9f, true, 0f, 0f, 4.3f, 0.5f, 4.7f) - 4.9f) < 0.001f
                && P.LowTierBonus(4.5f, 0.5f) == 0.25f && P.LowTierBonus(4.4f, 0.5f) == 0.5f && Ledger.Streak(1, 0.2f, 1.25f, 0.15f) == 2 && Ledger.Streak(1, 0.1f, 1.25f, 0.15f) == 0 && Ledger.Streak(1, 0.2f, 1.0f, 0.15f) == 0
                && Nicks.Blend("Pixel", "karma") == "Pixrma" && Nicks.Blend("Pixelah3", "donk") == "Pixenk" && Nicks.Blend("ab", "karma") == null && Nicks.Plain("Dąbrowski") == "Dabrowski" && Nicks.Parse(new[] { "[Poland]", "first Jan Ola", "nick a" })["poland"].First.Length == 2 && Nicks.FromName("Nikodem", "Dąbrowski", 3) == "nDabro" && Nicks.FromName("Bo", "Li", 0) == null
                && AcademyAsk.StandInFits(3.5f, 3f, 3.2f, 0.5f) && !AcademyAsk.StandInFits(3.2f, 3f, 3.2f, 0.5f) && !AcademyAsk.StandInFits(4.5f, 3f, 3.2f, 0.5f) && AcademyAsk.Graduates(4f, 19, false, 4f, 22) && AcademyAsk.Graduates(2f, 23, false, 4f, 22) && !AcademyAsk.Graduates(2f, 23, true, 4f, 22) && !AcademyAsk.Graduates(3.9f, 22, false, 4f, 22) && AcademyAsk.Wants(3.5f, 3f, 3f, 18, 0.5f, 1f) && AcademyAsk.Wants(3f, 4f, 2f, 18, 0.5f, 1f) && !AcademyAsk.Wants(3f, 3f, 2.5f, 18, 0.5f, 1f) && !AcademyAsk.Wants(4f, 3f, 2f, 27, 0.5f, 1f)
                && LoanPass.Eligible(20, 2f, 9, 0, 0, 23, 3f, 9) && !LoanPass.Eligible(20, 2f, 8, 0, 0, 23, 3f, 9) && LoanPass.Eligible(27, 3f, 12, 100, 100, 23, 3f, 9) && !LoanPass.Eligible(27, 3f, 12, 90, 100, 23, 3f, 9) && !LoanPass.Eligible(27, 2.9f, 12, 100, 100, 23, 3f, 9)
                && LoanPass.Eligible(27, 2f, 9, 0, 0, 23, 3f, 9, true) && !LoanPass.Eligible(27, 2f, 8, 0, 0, 23, 3f, 9, true)
                && LoanPass.MoodStep(7, false, true) == -1 && LoanPass.MoodStep(3, false, true) == 0 && LoanPass.MoodStep(7, false, false) == 0 && LoanPass.MoodStep(3, true, true) == 2 && LoanPass.MoodStep(6, true, false) == 1 && LoanPass.MoodStep(7, true, true) == 0;
        }
    }

    // The fast-forward loop stops after 7 days ("6 < daysPassed", native). Winding its counter back lets it run ff_days days.
    // Events, matches and popups still stop it, since the game checks those separately.
    public static class Skip
    {
        static int extra;
        public static void Hook(Harmony h)
        {
            try { var m = AccessTools.Method(typeof(CalendarController._NextDayLoop_d__54), "MoveNext"); h.Patch(m, new HarmonyMethod(typeof(Skip).GetMethod(nameof(Pre)))); Plugin.I.Log.LogInfo("growthv2: fast-forward length hooked"); }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: fast-forward patch not installed - " + e.Message); }
        }
        // returns the value the game's counter should take; extra counts the days already wound back
        public static int Step(int passed, int target, ref int extra)
        {
            if (passed < 7 || extra + passed >= target) return passed;
            extra += passed - 1; return 1;
        }
        public static void Pre(CalendarController._NextDayLoop_d__54 __instance)
        {
            try
            {
                if (__instance.__1__state == 0) { extra = 0; return; }
                if (__instance.__1__state != 3) return;
                FastForward.Passed = __instance._daysPassed_5__4;
                if (!Th.Has("ff_days")) return;
                int now = __instance._daysPassed_5__4, set = Step(now, (int)Th.G("ff_days"), ref extra);
                if (set != now) __instance._daysPassed_5__4 = set;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: fast-forward - " + e.Message); }
        }
    }

    // Two faults in LoanEngine.ProcessLoanReturn: the parent contract's clock stops while the player is away, and he keeps the loan wage.
    // The loan contract knows its start date and the months left then; the old wage is written down when the loan starts.
    public static class Loans
    {
        static int logged;
        public class Before { public int Months, Wage; }
        public static void Hook(Harmony h)
        {
            try
            {
                var m = AccessTools.Method(typeof(LoanEngine), "ProcessLoanReturn");
                h.Patch(m, new HarmonyMethod(typeof(Loans).GetMethod(nameof(Pre))), new HarmonyMethod(typeof(Loans).GetMethod(nameof(Post))));
                h.Patch(AccessTools.Method(typeof(MemberContract), "NewContract"), new HarmonyMethod(typeof(Loans).GetMethod(nameof(Start))));
                Plugin.I.Log.LogInfo("growthv2: loan return fix hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: loan return fix not installed - " + e.Message); }
        }
        public static int MonthsLeft(int stored, int sy, int sm, int sd, int ty, int tm, int td)
        {
            int gone = (ty - sy) * 12 + tm - sm - (td < sd ? 1 : 0);
            return Math.Max(1, stored - Math.Max(0, gone));
        }
        // wage before a loan, per player. Kept only on disk (no memory state to go stale); the mod saves and restores it with the career.
        static string WageFile { get { int slot = -1; try { slot = Convert.ToInt32(AccessTools.Method(Core.Growth, "Slot").Invoke(null, null)); } catch { } return Path.Combine(Plugin.StateDir, "growthv2-loans-" + slot + ".tsv"); } }
        static Dictionary<string, int> ReadWages(string f)
        {
            var d = new Dictionary<string, int>();
            if (File.Exists(f)) foreach (var l in File.ReadAllLines(f)) { var x = l.Split('\t'); if (x.Length == 2 && int.TryParse(x[1], out var w)) d[x[0]] = w; }
            return d;
        }
        // a null wage removes the entry
        static void SetWage(string id, int? wage)
        {
            var f = WageFile; var d = ReadWages(f); if (wage.HasValue) d[id] = wage.Value; else if (!d.Remove(id)) return;
            File.WriteAllLines(f, d.Select(kv => kv.Key + "\t" + kv.Value));
        }
        public static void Start(MemberContract __instance, ContractOffer __0)
        {
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("loan_fix") || Th.G("loan_fix") < 0.5f || __0 == null || __0.LoanDuration <= 0) return;
                if (!string.IsNullOrEmpty(__instance.LoanParentTeamId) || string.IsNullOrEmpty(__0.UserId) || __instance.Salary <= 0) return;
                SetWage(__0.UserId, __instance.Salary);
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: loan start - " + e.Message); }
        }
        public static void Pre(DataUser __0, out Before __state)
        {
            __state = null;
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("loan_fix") || Th.G("loan_fix") < 0.5f) return;
                var c = __0?.Contract; if (c == null || string.IsNullOrEmpty(c.LoanParentTeamId) || c.LoanParentMonthsRemaining < 1) return;
                var s = c.StartDate; var t = GlobalValues.CurrentDate;
                var b = new Before { Months = MonthsLeft(c.LoanParentMonthsRemaining, s.Year, s.Month, s.Day, t.Year, t.Month, t.Day) };
                ReadWages(WageFile).TryGetValue(__0.Id, out b.Wage);
                __state = b;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: loan return (read) - " + e.Message); }
        }
        public static void Post(DataUser __0, bool __result, Before __state)
        {
            if (__state == null || !__result) return;
            try
            {
                var c = __0.Contract; var o = c?.CurrentOffer; if (o == null) return;
                c.EndDate = GlobalValues.CurrentDate.Date.AddMonths(__state.Months); o.DurationMonth = __state.Months;
                if (__state.Wage > 0) c.Salary = __state.Wage;
                SetWage(__0.Id, null);
                if (logged++ < 10) Plugin.I.Log.LogInfo("growthv2: loan return - " + __0.Nick + ": " + __state.Months + " months left, wage " + (__state.Wage > 0 ? __state.Wage.ToString() : "unchanged"));
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: loan return (write) - " + e.Message); }
        }
    }

    // The mod gives newgens a club only when the game stops, at most 6 (of 18 looked at) per stop, so long fast-forwards starve them.
    // Both limits now grow with the weeks since the last stop. Which club takes whom is still the mod's choice by need.
    public static class DebutPace
    {
        static System.Reflection.FieldInfo lastF; static System.Reflection.MethodInfo today; static int weeks = 1, patched;
        public static int Weeks(double days) { return Math.Max(1, Math.Min(6, (int)Math.Ceiling(days / 7.0))); }
        public static int Scale(int limit) { return limit * weeks; }
        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            try
            {
                var t = a.GetType("Debuts"); lastF = AccessTools.Field(t, "_last"); today = AccessTools.Method(a.GetType("HomeData"), "Today", Type.EmptyTypes); patched = 0;
                h.Patch(AccessTools.Method(t, "Tick"), new HarmonyMethod(typeof(DebutPace).GetMethod(nameof(Pre))), transpiler: new HarmonyMethod(typeof(DebutPace).GetMethod(nameof(Limits))));
                if (patched == 2) Plugin.I.Log.LogInfo("growthv2: newgen placement pace hooked"); else Plugin.I.Log.LogWarning("growthv2: newgen placement pace - found " + patched + " limits of 2");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: newgen placement pace not installed - " + e.Message); }
        }
        public static void Pre()
        {
            try { var last = (DateTime)lastF.GetValue(null); var now = ((DateTime)today.Invoke(null, null)).Date; weeks = last == default || now <= last ? 1 : Weeks((now - last).TotalDays); }
            catch { weeks = 1; }
        }
        // the "6 placed" and "18 looked at" constants are multiplied right after they are loaded
        public static IEnumerable<CodeInstruction> Limits(IEnumerable<CodeInstruction> src)
        {
            var l = new List<CodeInstruction>(src); var scale = typeof(DebutPace).GetMethod(nameof(Scale)); patched = 0;
            for (int i = 0; i < l.Count; i++)
            {
                yield return l[i];
                var op = l[i].opcode; var next = i + 1 < l.Count ? l[i + 1].opcode : default;
                bool six = op == System.Reflection.Emit.OpCodes.Ldc_I4_6 && next.FlowControl == System.Reflection.Emit.FlowControl.Cond_Branch;
                bool eighteen = op == System.Reflection.Emit.OpCodes.Ldc_I4_S && Convert.ToInt32(l[i].operand) == 18 && next == System.Reflection.Emit.OpCodes.Call;
                if (six || eighteen) { patched++; yield return new CodeInstruction(System.Reflection.Emit.OpCodes.Call, scale); }
            }
        }
    }
}
