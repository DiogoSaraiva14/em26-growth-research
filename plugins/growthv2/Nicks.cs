using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using HarmonyLib;

namespace EM26GrowthV2
{
    // Newgen nicknames: some come from the player's own name, some from the editable list growthv2-nicks.txt, the rest stay the game's.
    // When a nick is taken and the pool is exhausted, the list and then a blend of two pool nicks come before the mod's numbering.
    public static class Nicks
    {
        static readonly System.Random R = new System.Random();
        static string[] custom = new string[0]; static Func<IntPtr, HashSet<string>> taken;
        // per country: first names, last names, nicknames
        public class Pool { public string[] First = new string[0], Last = new string[0], Nick = new string[0]; }
        static Dictionary<string, Pool> names = new Dictionary<string, Pool>(StringComparer.OrdinalIgnoreCase);
        public static Dictionary<string, Pool> Parse(IEnumerable<string> lines)
        {
            var d = new Dictionary<string, Pool>(StringComparer.OrdinalIgnoreCase); Pool p = null;
            foreach (var raw in lines)
            {
                var l = raw.Trim();
                if (l.Length == 0 || l[0] == '#') continue;
                if (l[0] == '[' && l[l.Length - 1] == ']') { d[l.Substring(1, l.Length - 2).Trim()] = p = new Pool(); continue; }
                var w = l.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries); if (p == null || w.Length < 2) continue;
                var rest = w.Skip(1).ToArray();
                if (w[0] == "first") p.First = rest; else if (w[0] == "last") p.Last = rest; else if (w[0] == "nick") p.Nick = rest;
            }
            return d;
        }
        public static void LoadNames(string f)
        {
            if (File.Exists(f)) names = Parse(File.ReadAllLines(f));
            Plugin.I.Log.LogInfo("growthv2: names for " + names.Count + " countries");
        }
        public static void Load(string f)
        {
            if (File.Exists(f)) custom = File.ReadAllLines(f).Select(l => l.Trim()).Where(l => l.Length >= 2 && l.Length <= 14 && !l.StartsWith("#")).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
            Plugin.I.Log.LogInfo("growthv2: " + custom.Length + " custom nicknames");
        }
        // front of one nick + back of another; null when the result is not a usable nick
        public static string Blend(string a, string b)
        {
            a = Letters(a); b = Letters(b);
            if (a.Length < 3 || b.Length < 3) return null;
            var s = a.Substring(0, (a.Length + 1) / 2) + b.Substring(b.Length / 2);
            return s.Length >= 3 && s.Length <= 10 && !s.Equals(a, StringComparison.OrdinalIgnoreCase) && !s.Equals(b, StringComparison.OrdinalIgnoreCase) ? s : null;
        }
        // trailing numbers are what we are getting rid of
        static string Letters(string s) { return (s ?? "").TrimEnd('0', '1', '2', '3', '4', '5', '6', '7', '8', '9'); }

        // plain a-z of a name: accents dropped, the few letters that do not decompose mapped by hand
        public static string Plain(string s)
        {
            var sb = new StringBuilder();
            foreach (var ch in (s ?? "").Normalize(NormalizationForm.FormD))
            {
                var c = ch == 'ł' ? 'l' : ch == 'Ł' ? 'L' : ch == 'ø' ? 'o' : ch == 'Ø' ? 'O' : ch == 'đ' ? 'd' : ch == 'Đ' ? 'D' : ch;
                if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')) sb.Append(c);
            }
            return sb.ToString();
        }
        static string Cut(string s, int n) { return s.Length <= n ? s : s.Substring(0, n); }
        static string Cap(string s) { return s.Length == 0 ? s : char.ToUpperInvariant(s[0]) + s.Substring(1).ToLowerInvariant(); }
        // the ways pros turn a name into a handle; null when the name is too short for that style
        public const int Styles = 7;
        public static string FromName(string first, string last, int style)
        {
            string f = Plain(first).ToLowerInvariant(), l = Plain(last).ToLowerInvariant();
            if (f.Length < 3 || l.Length < 3) return null;
            string s;
            switch (style)
            {
                case 0: s = Cut(l, 5); break;                              // dabro
                case 1: s = Cap(Cut(l, 3) + "y"); break;                   // Daby
                case 2: s = Cap(Cut(f, 4)); break;                         // Niko
                case 3: s = f.Substring(0, 1) + Cap(Cut(l, 5)); break;     // nDabro
                case 4: s = Cut(f, 3) + Cut(l, 3); break;                  // nikdab
                case 5: s = Cut(f, 3) + "z"; break;                        // nikz
                default: s = Cut(l, 4) + "i"; break;                       // dabri
            }
            return s.Length >= 3 && s.Length <= 10 ? s : null;
        }

        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            try
            {
                var regens = a.GetType("Regens");
                taken = (Func<IntPtr, HashSet<string>>)Delegate.CreateDelegate(typeof(Func<IntPtr, HashSet<string>>), AccessTools.Method(regens, "Taken"));
                h.Patch(AccessTools.Method(regens, "FreeNick"), new HarmonyMethod(typeof(Nicks).GetMethod(nameof(Pre))));
                h.Patch(AccessTools.Method(regens, "UniqueNick"), new HarmonyMethod(typeof(Nicks).GetMethod(nameof(Born))));
                Plugin.I.Log.LogInfo("growthv2: newgen nicknames hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: newgen nicknames not installed - " + e.Message); }
        }

        static string FreeCustom(HashSet<string> used)
        {
            for (int i = 0; i < 40 && custom.Length > 0; i++) { var n = custom[R.Next(custom.Length)]; if (!used.Contains(n)) return n; }
            return null;
        }

        // every newgen, once: maybe a nick from his name or from the list (the mod's uniqueness check runs after)
        public static void Born(DataPlayer __0)
        {
            try
            {
                if (!Plugin.Apply.Value || __0 == null) return;
                Pool pool; names.TryGetValue(__0.Country ?? "", out pool);
                // the lists are men's names; women keep the game's
                if (pool != null && __0.IsMale && pool.First.Length > 0 && pool.Last.Length > 0 && R.NextDouble() < Th.G("name_from_list"))
                {
                    __0.Name = pool.First[R.Next(pool.First.Length)]; __0.Surname = pool.Last[R.Next(pool.Last.Length)];
                }
                double roll = R.NextDouble(), byName = Th.G("nick_from_name"), byList = Th.G("nick_from_list");
                if (roll >= byName + byList) return;
                var used = taken(__0.Pointer); string pick = null;
                if (roll < byName) for (int i = 0; i < 12 && pick == null; i++) { var n = FromName(__0.Name, __0.Surname, R.Next(Styles)); if (n != null && !used.Contains(n)) pick = n; }
                else
                {
                    // half from his country's handles, half from the common list
                    if (pool != null && pool.Nick.Length > 0 && R.Next(2) == 0) { var n = pool.Nick[R.Next(pool.Nick.Length)]; if (!used.Contains(n)) pick = n; }
                    pick = pick ?? FreeCustom(used);
                }
                if (pick != null) __0.Nick = pick;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: nickname - " + e.Message); }
        }

        // false = our nick is the result; true = the mod's own choice (a number)
        public static bool Pre(HashSet<string> __1, ref string __result)
        {
            try
            {
                if (!Plugin.Apply.Value || Th.G("nick_blend") < 0.5f) return true;
                for (int i = 0; i < 40; i++) { var n = NameDatabase.GetRandomNick(); if (!string.IsNullOrEmpty(n) && !__1.Contains(n)) { __result = n; return false; } }
                var c = FreeCustom(__1); if (c != null) { __result = c; return false; }
                for (int i = 0; i < 200; i++) { var n = Blend(NameDatabase.GetRandomNick(), NameDatabase.GetRandomNick()); if (n != null && !__1.Contains(n)) { __result = n; return false; } }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: nickname - " + e.Message); }
            return true;
        }
    }
}
