using System;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using BepInEx.Unity.IL2CPP.Hook;
using HarmonyLib;
using Il2CppInterop.Runtime;

namespace EM26GrowthV2
{
    // Past tournament seasons in memory (~1 GB each). theta cold_years=1: only last, this and next season stay. An older season that a page or
    // a yearly job asks for stays until 5 minutes after it was read: dropping it at once would re-read the whole file for every single event.
    public static unsafe class SeasonCache
    {
        const int GraceMs = 300000;
        static Assembly core; static IntPtr store; static string visitor; static long since; static bool waiting, said;
        static FieldInfo cold, head, next, item, count; static MethodInfo guarded;
        public static void Hook(Harmony h, Assembly a)
        {
            var t = a.GetType("ChunkCache"); var m = AccessTools.Method(t, "Guard"); var k = AccessTools.Method(a.GetType("Purge"), "Keep");
            guarded = AccessTools.Method(t, "Guarded"); cold = AccessTools.Field(t, "_colOff"); head = AccessTools.Field(t, "_headOff"); next = AccessTools.Field(t, "_nextOff"); item = AccessTools.Field(t, "_itemOff"); count = AccessTools.Field(t, "_countOff");
            if (m == null || k == null || guarded == null || cold == null || head == null || next == null || item == null || count == null) { Plugin.I.Log.LogWarning("growthv2: ChunkCache not as expected - season cache unchanged"); return; }
            core = a; visitor = null; waiting = false;
            h.Patch(m, new HarmonyMethod(typeof(SeasonCache).GetMethod(nameof(Pre)))); h.Patch(k, null, new HarmonyMethod(typeof(SeasonCache).GetMethod(nameof(Tick))));
            Plugin.I.Log.LogInfo("growthv2: season cache limit hooked");
        }
        // guardedCount = last/next season in the list; they are never evicted, so the limit may not go below them
        public static int Limit(int guardedCount, float years, bool visiting) { return guardedCount + Math.Max(Math.Max(0, (int)years - 1), visiting ? 1 : 0); }
        public static void Pre(IntPtr self, ref int want)
        {
            if (!Th.Has("cold_years") || Th.G("cold_years") < 1f || want != 3) return;
            try
            {
                int co = (int)cold.GetValue(null); if (co < 0) return;      // the mod has not found the list's layout yet
                IntPtr list = *(IntPtr*)(self + co); if (list == IntPtr.Zero) return;
                int year = HomeYear(); if (year < 2000) return;
                int ho = (int)head.GetValue(null), no = (int)next.GetValue(null), io = (int)item.GetValue(null), n = *(int*)(list + (int)count.GetValue(null)), g = 0; string last = null;
                IntPtr node = *(IntPtr*)(list + ho);
                for (int i = 0; i < n && node != IntPtr.Zero; i++, node = *(IntPtr*)(node + no))
                {
                    string key = IL2CPP.Il2CppStringToManaged(*(IntPtr*)(node + io));
                    if ((bool)guarded.Invoke(null, new object[] { key, year })) g++; else last = key;
                }
                if (last != visitor) { visitor = last; since = Environment.TickCount64; }
                bool visiting = last != null && Environment.TickCount64 - since < GraceMs;
                store = self; waiting = visiting; want = Limit(g, Th.G("cold_years"), visiting);
                if (!said) { said = true; Plugin.I.Log.LogInfo("growthv2: older tournament seasons are dropped (cold_years " + Th.G("cold_years") + ")"); }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: season cache - " + e.Message); }
        }
        static int HomeYear() { return ((DateTime)AccessTools.Method(core.GetType("HomeData"), "Today").Invoke(null, null)).Year; }
        // main thread, every frame: the game evicts only when it reads another season, so ask it once the visit is over
        public static void Tick()
        {
            if (!waiting || Environment.TickCount64 - since < GraceMs || Busy(core)) return;
            waiting = false;
            try { var s = Singleton<DataTournaments>.Instance; if (s != null && s.Pointer == store) { s.EvictColdIfNeeded(); Plugin.I.Log.LogInfo("growthv2: " + visitor + " let go again"); visitor = null; } }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: season cache - " + e.Message); }
        }
        public static bool Busy(Assembly a) { return (bool)AccessTools.Field(a.GetType("Day"), "Running").GetValue(null) || (bool)AccessTools.Property(a.GetType("Autosave"), "Saving").GetValue(null); }
    }

    // Every WeaponStats owns a dictionary "hits per body part" that only a watched match fills: 0.86 million empty ones per season, 96 bytes each.
    // theta lean_maps=1: they all point at one empty dictionary, and the three places that write get their own first.
    public static unsafe class LeanMaps
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void CtorD(IntPtr self, IntPtr mi);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void MergeD(IntPtr self, IntPtr other, IntPtr mi);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void HitD(IntPtr self, int part, int damage, IntPtr mi);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void RoundHitD(IntPtr self, int weapon, int part, int damage, IntPtr mi);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate IntPtr ReadD(IntPtr self, IntPtr reader, IntPtr options, IntPtr mi);
        static readonly CtorD ctor = Ctor; static readonly MergeD merge = Merge; static readonly HitD hit = Hit; static readonly RoundHitD roundHit = RoundHit; static readonly ReadD read = Read;
        static MergeD merge0; static HitD hit0; static RoundHitD roundHit0; static ReadD read0; static CtorD ctor0;
        static readonly System.Collections.Generic.List<INativeDetour> keep = new System.Collections.Generic.List<INativeDetour>();
        static Il2CppSystem.Collections.Generic.Dictionary<BodyPart, int> empty; static IntPtr shared; static int mapOff, countOff; static bool tried;
        // once per game start, never undone: maps already shared must stay protected
        public static void Install()
        {
            if (tried || !Th.Has("lean_maps") || Th.G("lean_maps") < 0.5f) return; tried = true;
            try
            {
                empty = new Il2CppSystem.Collections.Generic.Dictionary<BodyPart, int>(); shared = empty.Pointer;
                mapOff = Off(Il2CppClassPointerStore<WeaponStats>.NativeClassPtr, "_hitMap"); countOff = Off(IL2CPP.il2cpp_object_get_class(shared), "_count");
                // writers first: if one of them cannot be hooked, nothing is shared
                Add(typeof(RoundRecord), "Hit_Public_Void_WeaponType_BodyPart_Int32_", roundHit, out roundHit0); Add(typeof(WeaponStats), "Hit_Public_Void_BodyPart_Int32_", hit, out hit0);
                Add(typeof(WeaponStats), "Merge_Public_Void_WeaponStats_", merge, out merge0);
                Add(typeof(WeaponStats), "_ctor_Public_Void_", ctor, out ctor0); Add(typeof(WeaponStats.WeaponStatsFormatter), "Deserialize_", read, out read0);
                Plugin.I.Log.LogInfo("growthv2: empty hit maps are shared");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: hit maps not (all) shared - " + e.Message); }
        }
        static int Off(IntPtr klass, string field) { var f = IL2CPP.il2cpp_class_get_field_from_name(klass, field); if (f == IntPtr.Zero) throw new Exception(field + " not found"); return (int)IL2CPP.il2cpp_field_get_offset(f); }
        public static FieldInfo Info(Type t, string name) { return t.GetFields(BindingFlags.Static | BindingFlags.NonPublic).Single(f => f.Name.StartsWith("NativeMethodInfoPtr_" + name)); }
        static void Add<T>(Type t, string name, T to, out T orig) where T : Delegate
        {
            var info = (IntPtr)Info(t, name).GetValue(null); IntPtr code = *(IntPtr*)info;
            if (*(byte*)code == 0xE9 || *(ushort*)code == 0x25FF) throw new Exception(name + " is already hooked");
            keep.Add(INativeDetour.CreateAndApply(code, to, out orig));
        }
        static void Set(IntPtr ws, IntPtr map) { IL2CPP.il2cpp_gc_wbarrier_set_field(ws, ws + mapOff, map); }
        static IntPtr Map(IntPtr ws) { return *(IntPtr*)(ws + mapOff); }
        static void Own(IntPtr ws) { if (ws != IntPtr.Zero && Map(ws) == shared) Set(ws, new Il2CppSystem.Collections.Generic.Dictionary<BodyPart, int>().Pointer); }
        static void Ctor(IntPtr self, IntPtr mi) { Set(self, shared); }
        static void Merge(IntPtr self, IntPtr other, IntPtr mi) { if (other != IntPtr.Zero && Map(other) != IntPtr.Zero && *(int*)(Map(other) + countOff) > 0) Own(self); merge0(self, other, mi); }
        static void Hit(IntPtr self, int part, int damage, IntPtr mi) { Own(self); hit0(self, part, damage, mi); }
        static void RoundHit(IntPtr self, int weapon, int part, int damage, IntPtr mi)
        {
            try { var w = new RoundRecord(self).WeaponStatsContainer?[(WeaponType)weapon]; if (w != null) Own(w.Pointer); } catch { }
            roundHit0(self, weapon, part, damage, mi);
        }
        static IntPtr Read(IntPtr self, IntPtr reader, IntPtr options, IntPtr mi)
        {
            var ws = read0(self, reader, options, mi);
            if (ws != IntPtr.Zero && Map(ws) != IntPtr.Zero && *(int*)(Map(ws) + countOff) == 0) Set(ws, shared);
            return ws;
        }
    }
}
