using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using BepInEx;
using BepInEx.Unity.IL2CPP;
using Il2CppInterop.Runtime.Injection;
using UnityEngine;

namespace EM26SettingsDump
{
    // Read-only: prints the live tuning values of a few game components to BepInEx/settings-dump.txt.
    [BepInPlugin("local.em26.settingsdump", "EM26 Settings Dump", "1.0.0")]
    public class Plugin : BasePlugin
    {
        public static Plugin Instance;
        public override void Load()
        {
            Instance = this;
            ClassInjector.RegisterTypeInIl2Cpp<Dumper>();
            AddComponent<Dumper>();
            Log.LogInfo("settings dump: waiting for the game's components (load a career if nothing appears)");
        }
    }

    public class Dumper : MonoBehaviour
    {
        public Dumper(IntPtr ptr) : base(ptr) { }

        static readonly string[] Targets = {
            "AiEconomyPasses", "BasecampEngine", "ShopEngine", "ItemPricing", "DataShopItems",
            "FinancesEventEngine", "AiRosterLifecyclePasses", "AiEventReactionPasses", "AiListingPasses", "AiMarketTiers"
        };
        readonly HashSet<string> done = new HashSet<string>();
        float next;
        int ticks;

        void Update()
        {
            if (Time.realtimeSinceStartup < next) return;
            next = Time.realtimeSinceStartup + 5f;
            ticks++;
            try { Scan(); } catch (Exception e) { Plugin.Instance.Log.LogWarning("settings dump: " + e.Message); }
        }

        static Type Find(string name)
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (!asm.GetName().Name.Equals("EsportsManager", StringComparison.OrdinalIgnoreCase)) continue;
                Type[] ts;
                try { ts = asm.GetTypes(); } catch (ReflectionTypeLoadException e) { ts = e.Types.Where(t => t != null).ToArray(); }
                var t = ts.FirstOrDefault(x => x.Name == name && !x.IsNested);
                if (t != null) return t;
            }
            return null;
        }

        void Scan()
        {
            var path = Path.Combine(Paths.BepInExRootPath, "settings-dump-2.txt");
            foreach (var name in Targets)
            {
                if (done.Contains(name)) continue;
                var t = Find(name);
                if (t == null) { done.Add(name); File.AppendAllText(path, $"## {name}: type not found\n"); continue; }
                object inst = null;
                var ip = t.GetProperty("Instance", BindingFlags.Public | BindingFlags.Static | BindingFlags.NonPublic);
                if (ip != null) { try { inst = ip.GetValue(null); } catch { } }
                bool hasInstanceMember = ip != null;
                if (hasInstanceMember && inst == null && ticks < 60) continue; // wait up to ~5 min for the scene
                var sb = new StringBuilder();
                sb.AppendLine($"## {name} ({(inst != null ? "instance" : "statics only")})");
                Dump(t, inst, sb);
                File.AppendAllText(path, sb.ToString() + "\n");
                done.Add(name);
                Plugin.Instance.Log.LogInfo($"settings dump: wrote {name}");
            }
            if (!done.Contains("__catalog")) TryCatalog();
            if (done.Count >= Targets.Length + 1) { Plugin.Instance.Log.LogInfo("settings dump: finished - " + path); enabled = false; }
        }


        // Shop catalog: every ItemSO loaded in memory, with its bonuses, written to BepInEx/shop-dump.txt
        void TryCatalog()
        {
            var itemT = Find("ItemSO");
            if (itemT == null) { done.Add("__catalog"); return; }
            var m = typeof(Resources).GetMethod("FindObjectsOfTypeAll", new[] { typeof(Il2CppSystem.Type) });
            var arr = m.Invoke(null, new object[] { Il2CppInterop.Runtime.Il2CppType.From(itemT) }) as IEnumerable;
            if (arr == null) return;
            var lines = new List<string>();
            foreach (var o in arr)
            {
                try
                {
                    var ptr = ((Il2CppInterop.Runtime.InteropTypes.Il2CppObjectBase)o).Pointer;
                    var item = Activator.CreateInstance(itemT, ptr);
                    string nm = ((UnityEngine.Object)o).name;
                    lines.Add(nm + " => " + Inline(item, 3));
                }
                catch (Exception e) { lines.Add("item error: " + e.Message); }
            }
            if (lines.Count == 0 && ticks < 60) return; // wait for the shop to load
            var path = Path.Combine(Paths.BepInExRootPath, "shop-dump.txt");
            File.WriteAllText(path, $"ItemSO count: {lines.Count}\n" + string.Join("\n", lines.OrderBy(x => x)) + "\n");
            Plugin.Instance.Log.LogInfo($"settings dump: wrote {lines.Count} shop items to shop-dump.txt");
            done.Add("__catalog");
        }

        static string Inline(object o, int depth)
        {
            if (o == null) return "null";
            var t = o.GetType();
            if (Simple(t)) return o.ToString();
            if (depth <= 0) return "{...}";
            var parts = new List<string>();
            if (o is IEnumerable en && !(o is string))
            {
                int n = 0;
                foreach (var x in en) { parts.Add(Inline(x, depth - 1)); if (++n >= 80) { parts.Add("..."); break; } }
                return "[" + string.Join(", ", parts) + "]";
            }
            var flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly;
            foreach (var p in t.GetProperties(flags))
            {
                if (!p.CanRead || p.GetIndexParameters().Length > 0 || p.Name.StartsWith("NativeFieldInfoPtr") || p.Name == "Pointer" || p.Name == "ObjectClass" || p.Name == "WasCollected") continue;
                try { parts.Add(p.Name + "=" + Inline(p.GetValue(o), depth - 1)); } catch { }
            }
            return "{" + string.Join("; ", parts) + "}";
        }

        static bool Simple(Type t) => t.IsPrimitive || t.IsEnum || t == typeof(string) || t == typeof(decimal)
            || t.FullName == "UnityEngine.Vector2" || t.FullName == "UnityEngine.Vector3" || t.FullName == "UnityEngine.Vector2Int";

        static void Dump(Type t, object inst, StringBuilder sb)
        {
            var flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly | BindingFlags.Static | (inst != null ? BindingFlags.Instance : 0);
            foreach (var p in t.GetProperties(flags).OrderBy(x => x.Name))
            {
                if (!p.CanRead || p.GetIndexParameters().Length > 0 || p.Name.StartsWith("NativeFieldInfoPtr") || p.Name == "Instance") continue;
                bool isStatic = p.GetMethod != null && p.GetMethod.IsStatic;
                if (!isStatic && inst == null) continue;
                Emit(p.Name, p.PropertyType, () => p.GetValue(isStatic ? null : inst), sb);
            }
            foreach (var f in t.GetFields(flags).OrderBy(x => x.Name))
            {
                if (f.Name.StartsWith("NativeFieldInfoPtr") || f.FieldType == typeof(IntPtr)) continue;
                if (!f.IsStatic && inst == null) continue;
                Emit(f.Name, f.FieldType, () => f.GetValue(f.IsStatic ? null : inst), sb);
            }
        }

        static void Emit(string name, Type type, Func<object> get, StringBuilder sb)
        {
            try
            {
                if (Simple(type)) { sb.AppendLine($"  {name} = {get()}"); return; }
                if (typeof(IEnumerable).IsAssignableFrom(type) && type != typeof(string))
                {
                    var v = get() as IEnumerable;
                    if (v == null) return;
                    var items = new List<string>();
                    foreach (var x in v)
                    {
                        if (x == null) { items.Add("null"); continue; }
                        if (!Simple(x.GetType())) return; // only arrays/lists of plain values
                        items.Add(x.ToString());
                        if (items.Count >= 64) { items.Add("..."); break; }
                    }
                    sb.AppendLine($"  {name} = [{string.Join(", ", items)}]");
                }
            }
            catch { /* unreadable member: skip */ }
        }
    }
}
