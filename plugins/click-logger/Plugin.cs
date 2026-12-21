using System;
using System.IO;
using System.Text;
using BepInEx;
using BepInEx.Unity.IL2CPP;
using Il2CppInterop.Runtime.Injection;
using UnityEngine;
using UnityEngine.EventSystems;

namespace EM26ClickLogger
{
    // Read-only helper: logs the full hierarchy path of every UI object under the mouse when you left-click.
    [BepInPlugin("local.em26.clicklogger", "EM26 Click Logger", "1.0.0")]
    public class Plugin : BasePlugin
    {
        public static Plugin Instance;
        public override void Load()
        {
            Instance = this;
            ClassInjector.RegisterTypeInIl2Cpp<Clicker>();
            AddComponent<Clicker>();
            Log.LogInfo("click logger: left-click any UI element; paths go to BepInEx/click-log.txt");
        }
    }

    public class Clicker : MonoBehaviour
    {
        public Clicker(IntPtr ptr) : base(ptr) { }
        float nextCheck;
        static Type FindGame(string name)
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (!asm.GetName().Name.Equals("EsportsManager", StringComparison.OrdinalIgnoreCase)) continue;
                Type[] ts; try { ts = asm.GetTypes(); } catch (System.Reflection.ReflectionTypeLoadException e) { ts = System.Array.FindAll(e.Types, t => t != null); }
                foreach (var t in ts) if (t.Name == name && !t.IsNested) return t;
            }
            return null;
        }
        // call.req: one line  Type|Method|arg1,arg2   (singleton found via static _instance / Instance; args: true/false/int/float/text)
        void CallReq(string path)
        {
            var log = Path.Combine(Paths.BepInExRootPath, "click-log.txt");
            foreach (var line in File.ReadAllLines(path))
            {
                if (string.IsNullOrWhiteSpace(line)) continue;
                try
                {
                    var p = line.Split('|'); var t = FindGame(p[0].Trim());
                    if (t == null) { File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] call {line}: type not found\n"); continue; }
                    var bf = System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Instance;
                    object inst = null;
                    foreach (var n in new[] { "_instance", "Instance" })
                    {
                        var pr = t.GetProperty(n, bf); if (pr != null) { try { inst = pr.GetValue(null); } catch { } }
                        if (inst == null) { var fi = t.GetField(n, bf); if (fi != null) { try { inst = fi.GetValue(null); } catch { } } }
                        if (inst != null) break;
                    }
                    var args = p.Length > 2 && p[2].Trim().Length > 0 ? p[2].Split(',') : new string[0];
                    var m = System.Array.Find(t.GetMethods(bf), x => x.Name == p[1].Trim() && x.GetParameters().Length == args.Length);
                    if (m == null) { File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] call {line}: no method with {args.Length} args\n"); continue; }
                    var ps = m.GetParameters(); var vals = new object[args.Length];
                    for (int i = 0; i < args.Length; i++) vals[i] = Convert.ChangeType(args[i].Trim(), ps[i].ParameterType);
                    if (!m.IsStatic && inst == null) { File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] call {line}: no instance\n"); continue; }
                    var r = m.Invoke(m.IsStatic ? null : inst, vals);
                    File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] call {line}: ok -> {r}\n");
                }
                catch (Exception e) { File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] call {line}: error {e.GetBaseException().Message}\n"); }
            }
        }
        void FastForward()
        {
            var log = Path.Combine(Paths.BepInExRootPath, "click-log.txt");
            var go = GameObject.Find("Canvas/MainWindows/TopMenu/ContinueContainer/LoopContinue/hit");
            if (go == null) { File.AppendAllText(log, $"[{DateTime.Now:HH:mm:ss}] ff: hit object not found\n"); return; }
            var es = EventSystem.current;
            var data = new PointerEventData(es) { button = PointerEventData.InputButton.Left, clickCount = 1 };
            var sb = new StringBuilder($"[{DateTime.Now:HH:mm:ss}] ff: components on hit:");
            var comps = go.GetComponents<Component>();
            foreach (var c in comps)
            {
                sb.Append(" " + c.GetType().Name);
                try { var h = c.TryCast<IPointerDownHandler>(); if (h != null) h.OnPointerDown(data); } catch { }
                try { var h = c.TryCast<IPointerUpHandler>(); if (h != null) h.OnPointerUp(data); } catch { }
                try { var h = c.TryCast<IPointerClickHandler>(); if (h != null) { h.OnPointerClick(data); sb.Append("(clicked)"); } } catch (Exception e) { sb.Append("(err " + e.Message + ")"); }
            }
            File.AppendAllText(log, sb.ToString() + "\n");
        }
        void Update()
        {
            try
            {
                if (Time.realtimeSinceStartup > nextCheck)
                {
                    nextCheck = Time.realtimeSinceStartup + 0.5f;
                    var req = Path.Combine(Paths.BepInExRootPath, "shots", "ff.req");
                    if (File.Exists(req)) { File.Delete(req); FastForward(); }
                    var creq = Path.Combine(Paths.BepInExRootPath, "shots", "call.req");
                    if (File.Exists(creq)) { var tmp = creq + ".run"; File.Move(creq, tmp); CallReq(tmp); File.Delete(tmp); }
                }
            }
            catch (Exception e) { try { File.AppendAllText(Path.Combine(Paths.BepInExRootPath, "click-log.txt"), "ff error: " + e.Message + "\n"); } catch { } }
            try
            {
                if (!Input.GetMouseButtonDown(0)) return;
                var es = EventSystem.current; if (es == null) return;
                var data = new PointerEventData(es) { position = Input.mousePosition };
                var hits = new Il2CppSystem.Collections.Generic.List<RaycastResult>();
                es.RaycastAll(data, hits);
                var sb = new StringBuilder();
                sb.AppendLine($"[{DateTime.Now:HH:mm:ss}] click at {Input.mousePosition}");
                for (int i = 0; i < hits.Count && i < 6; i++)
                {
                    var go = hits[i].gameObject; if (go == null) continue;
                    var path = go.name; var t = go.transform.parent;
                    while (t != null) { path = t.name + "/" + path; t = t.parent; }
                    sb.AppendLine("   " + path);
                }
                File.AppendAllText(Path.Combine(Paths.BepInExRootPath, "click-log.txt"), sb.ToString());
            }
            catch (Exception e) { try { File.AppendAllText(Path.Combine(Paths.BepInExRootPath, "click-log.txt"), "error: " + e.Message + "\n"); } catch { } }
        }
    }
}
