using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using HarmonyLib;

namespace EM26GrowthV2
{
    // The iamgri mod keeps these AI-club counters in memory only and starts a new core whenever a career is left, so they were lost on every load.
    // They are written just before the mod collects its files for a save, and read back once the career is loaded.
    public static class AiMemory
    {
        // Keep = days after which a dated entry no longer matters to the mod (0 = always kept)
        static readonly (string Type, string Field, int Keep)[] Names =
        {
            ("SquadMoves", "_benched", 0), ("SquadMoves", "_last", 0), ("SquadMoves", "_keepFit", 120), ("AcademyMoves", "_last", 0), ("ClubPlan", "_owed", 0),
            ("AiClauses", "_lastScan", 0), ("UserBids", "_bidFor", 30), ("AiIdentity", "_refusingSince", 0), ("SquadNeeds", "_tried", 45)
        };
        class Slot { public string Name; public FieldInfo F, Pass; public int Keep; public bool Busy { get { return Pass != null && Pass.GetValue(null) != null; } } }
        static List<Slot> S = new List<Slot>(); static Slot bench; static MethodInfo today, clausesLoad, myTeam;
        static volatile bool need; static string loaded; static volatile Dictionary<string, int> hold; static readonly CultureInfo C = CultureInfo.InvariantCulture;

        static bool On { get { return Plugin.Apply.Value && Th.Has("ai_memory") && Th.G("ai_memory") > 0.5f; } }
        static DateTime Today() { return ((DateTime)today.Invoke(null, null)).Date; }
        static string FileOf(string slot) { return Path.Combine(Plugin.StateDir, "growthv2-aimem-" + string.Concat(slot.Split(Path.GetInvalidFileNameChars())) + ".tsv"); }

        public static void Hook(Harmony h, Assembly a)
        {
            try
            {
                Bind(a); if (!On) return;
                var tick = AccessTools.Method(a.GetType("SquadMoves"), "Tick"); var build = AccessTools.Method(a.GetType("CareerFiles"), "PostBuild"); var back = AccessTools.Method(a.GetType("CareerFiles"), "Restore");
                if (S.Count != Names.Length || today == null || myTeam == null || clausesLoad == null || tick == null || build == null || back == null) { Plugin.I.Log.LogWarning("growthv2: AI memory not installed - " + S.Count + " of " + Names.Length + " fields found, or a method is missing"); return; }
                h.Patch(back, null, new HarmonyMethod(typeof(AiMemory).GetMethod(nameof(RestorePost))));
                h.Patch(tick, new HarmonyMethod(typeof(AiMemory).GetMethod(nameof(TickPre))), new HarmonyMethod(typeof(AiMemory).GetMethod(nameof(TickPost))));
                h.Patch(build, new HarmonyMethod(typeof(AiMemory).GetMethod(nameof(SavePre))));
                Plugin.I.Log.LogInfo("growthv2: AI memory hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: AI memory not installed - " + e.Message); }
        }
        public static void Bind(Assembly a)
        {
            var l = new List<Slot>();
            foreach (var n in Names)
            {
                var t = a.GetType(n.Type); var f = t == null ? null : AccessTools.Field(t, n.Field);
                if (f != null) l.Add(new Slot { Name = n.Type + "." + n.Field, F = f, Keep = n.Keep, Pass = t.GetField("_pending", BindingFlags.Static | BindingFlags.NonPublic) });
            }
            S = l; bench = l.FirstOrDefault(s => s.Name == "SquadMoves._benched"); hold = null; loaded = null; need = true;
            var hd = a.GetType("HomeData"); today = AccessTools.Method(hd, "Today", Type.EmptyTypes); myTeam = AccessTools.Method(hd, "MyTeamId", Type.EmptyTypes); clausesLoad = AccessTools.Method(a.GetType("AiClauses"), "Load", Type.EmptyTypes);
        }

        public static void RestorePost() { need = true; }

        public static void TickPre()
        {
            try
            {
                if (bench.Busy) return; hold = null;
                string slot = SlotController.CurrentSlot; if (string.IsNullOrEmpty(slot) || (!need && slot == loaded) || myTeam.Invoke(null, null) == null) return;
                var now = Today(); if (now.Year < 2000) return;
                clausesLoad.Invoke(null, null); // it sets _lastScan itself on its first call for a career
                string f = FileOf(slot); int n = Read(File.Exists(f) ? File.ReadAllLines(f) : new string[0], now); loaded = slot; need = false;
                Plugin.I.Log.LogInfo("growthv2: AI memory - slot " + slot + ", " + n + " entries read");
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: AI memory load - " + e.Message); }
        }
        // the weekly pass starts in one frame and counts from the next one on: keep the counts from before it, for a save made while it runs
        public static void TickPost() { try { if (hold == null && bench.Busy) hold = new Dictionary<string, int>((Dictionary<string, int>)bench.F.GetValue(null)); } catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: AI memory - " + e.Message); } }

        // may run on the mod's autosave thread while the main thread goes on
        public static void SavePre()
        {
            try
            {
                string slot = SlotController.CurrentSlot; if (string.IsNullOrEmpty(slot) || need || slot != loaded) return;
                string text = null; for (int i = 0; text == null; i++) try { text = Write(Today()); } catch (InvalidOperationException) { if (i == 4) throw; Thread.Sleep(20); }
                string f = FileOf(slot); File.WriteAllText(f + ".tmp", text); File.Move(f + ".tmp", f, true);
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: AI memory save - " + e.Message); }
        }

        public static string Write(DateTime now)
        {
            var sb = new System.Text.StringBuilder("#\t" + Str(now) + "\n"); var before = S.Select(s => s.Busy).ToArray();
            for (int i = 0; i < S.Count; i++)
            {
                var s = S[i]; object v = s.F.GetValue(null); bool busy = before[i] || s.Busy;
                // a pass cut by the save is run again after the load: its date is written as "never" and the bench counts as they were before it
                if (v is DateTime d) { sb.Append(s.Name).Append("\t\t").Append(Str(busy ? default : d)).Append('\n'); continue; }
                if (s == bench && busy) v = hold ?? throw new InvalidOperationException("the weekly pass is just starting");
                lock (v) foreach (DictionaryEntry e in (IDictionary)v)
                {
                    if (s.Keep > 0 && (now - (e.Value is long t ? new DateTime(t) : (DateTime)e.Value)).TotalDays > s.Keep) continue;
                    sb.Append(s.Name).Append('\t').Append(e.Key).Append('\t').Append(Str(e.Value)).Append('\n');
                }
            }
            return sb.ToString();
        }
        public static int Read(string[] lines, DateTime now)
        {
            foreach (var s in S)
            {
                if (s.F.GetValue(null) is IDictionary d) lock (d) d.Clear();
                else if (s.Name != "AiClauses._lastScan") s.F.SetValue(null, default(DateTime));
            }
            if (lines.Length == 0 || !lines[0].StartsWith("#\t") || (DateTime)Val(lines[0].Substring(2), typeof(DateTime)) > now) return 0; // none, or from a later day than this save
            int n = 0;
            foreach (var l in lines.Skip(1))
            {
                try
                {
                    var p = l.Split('\t', 3); var s = S.FirstOrDefault(x => x.Name == p[0]); if (s == null) continue;
                    if (s.F.GetValue(null) is IDictionary d) { var v = Val(p[2], s.F.FieldType.GetGenericArguments()[1]); lock (d) d[p[1]] = v; }
                    // no scan date after the mod's own load = it has no clause file and scans at once: leave that
                    else if (s.Name != "AiClauses._lastScan" || (DateTime)s.F.GetValue(null) != default) s.F.SetValue(null, Val(p[2], typeof(DateTime)));
                    n++;
                }
                catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: AI memory line - " + e.Message); }
            }
            return n;
        }

        static FieldInfo[] Parts(Type t) { return t.GetFields(BindingFlags.Instance | BindingFlags.Public); }
        static string Str(object v)
        {
            if (v is DateTime d) return d.Ticks.ToString(C);
            if (v == null || v is string || v is IConvertible) return Convert.ToString(v, C).Replace('\t', ' ').Replace('\n', ' ').Replace('\r', ' ');
            return string.Join("\t", Parts(v.GetType()).Select(f => Str(f.GetValue(v)))); // ClubPlan.Debt
        }
        static object Val(string s, Type t)
        {
            if (t == typeof(DateTime)) return new DateTime(long.Parse(s, C));
            if (t == typeof(string) || t.IsPrimitive) return Convert.ChangeType(s, t, C);
            var o = Activator.CreateInstance(t, true); var p = s.Split('\t'); var f = Parts(t); if (p.Length != f.Length) throw new FormatException(t.Name + " has " + f.Length + " parts, the file " + p.Length);
            for (int i = 0; i < f.Length; i++) f[i].SetValue(o, Val(p[i], f[i].FieldType)); return o;
        }
    }
}
