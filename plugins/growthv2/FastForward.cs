using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;

namespace EM26GrowthV2
{
    // The fast-forward button covers ff_month days as a chain of the game's own 7-day runs. Between two runs the mod's
    // AI gets the same stop it gets today: the next run starts only once its queues are empty and every gated tick had a turn.
    // ff_fps raises the frame cap meanwhile: the mod's turns are counted in frames (one in 120), so they come sooner in the same order.
    public static class FastForward
    {
        // the longest wait for a turn is one round of the mod's gates (120 frames); a queue that starts shows Busy and restarts the count
        const int QuietFrames = 150; const float QuietSeconds = 1.5f;
        static readonly List<Func<bool>> busy = new List<Func<bool>>();
        static int done, quiet, savedFps; static float since; static bool chaining, was, ours, boosted;
        public static int Passed;   // the game's day counter, last seen by Skip.Pre

        public enum Act { Wait, Click, End }
        // passed < 7 = the run was cut short (match, popup); the chain never pushes past that
        public static Act Next(bool chaining, int done, int target, int passed, int quietFrames, float quietSeconds, bool canClick)
        {
            if (quietFrames < QuietFrames || quietSeconds < QuietSeconds) return Act.Wait;
            return chaining && passed >= 7 && done < target && canClick ? Act.Click : Act.End;
        }

        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            try
            {
                busy.Clear();
                foreach (var n in new[] { "Lineups", "SquadMoves", "AcademyMoves", "AiClauses", "Reputation", "RolePrefs", "Autosave" })
                {
                    var get = AccessTools.PropertyGetter(a.GetType(n), "Busy");
                    if (get == null) { Plugin.I.Log.LogWarning("growthv2: fast-forward chain off - " + n + ".Busy not found"); return; }
                    busy.Add((Func<bool>)Delegate.CreateDelegate(typeof(Func<bool>), get));
                }
                // the weekly ranking reads its events in 4 ms slices and has no Busy flag
                var read = AccessTools.Field(a.GetType("Vrs"), "_toRead");
                if (read != null) busy.Add(() => ((System.Collections.ICollection)read.GetValue(null)).Count > 0);
                h.Patch(AccessTools.Method(typeof(CalendarController), "ClickContinue"), new HarmonyMethod(typeof(FastForward).GetMethod(nameof(Clicked))));
                h.Patch(AccessTools.Method(a.GetType("DayPace"), "Tick"), null, new HarmonyMethod(typeof(FastForward).GetMethod(nameof(Frame))));
                Plugin.I.Log.LogInfo("growthv2: fast-forward chain hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: fast-forward chain not installed - " + e.Message); }
        }

        // the argument is the button: true = fast forward, false = one day
        public static void Clicked(bool __0)
        {
            // if no run starts (Continue held), the settle below still ends the chain and gives the frame cap back
            Passed = 0; pending = true; quiet = 0; since = Time.realtimeSinceStartup;
            if (ours) return;
            chaining = __0 && Th.G("ff_month") > 7; done = 0;
            if (__0 && !boosted && Th.G("ff_fps") > 0 && QualitySettings.vSyncCount == 0)
            {
                savedFps = Application.targetFrameRate; Application.targetFrameRate = (int)Th.G("ff_fps"); boosted = true;
            }
        }

        static void End(string why)
        {
            chaining = false;
            if (boosted) { Application.targetFrameRate = savedFps; boosted = false; }
            if (why != null) Plugin.I.Log.LogInfo("growthv2: stop settled - " + why);
        }

        static bool pending;
        public static void Frame()
        {
            try
            {
                var c = CalendarController.Instance;
                if (c == null) { if (chaining || boosted) End(null); was = pending = false; return; }
                // right-click or Esc hands control back to the player
                if (chaining && (Input.GetKeyDown(KeyCode.Escape) || Input.GetMouseButtonDown(1))) { chaining = false; Plugin.I.Log.LogInfo("growthv2: fast-forward chain cancelled"); }
                bool run = c.IsDayInProgress;
                if (run) { was = true; pending = false; return; }
                if (was) { was = false; pending = true; quiet = 0; since = Time.realtimeSinceStartup; done += Math.Min(Passed, 7); }
                if (!pending) return;
                if (busy.Any(b => b())) { quiet = 0; since = Time.realtimeSinceStartup; return; }
                var act = Next(chaining, done, (int)Th.G("ff_month"), Passed, ++quiet, Time.realtimeSinceStartup - since, c.IsContinueInteractable);
                if (act == Act.Wait) return;
                pending = false;
                if (act == Act.Click) { ours = true; try { c.ClickContinue(true); } finally { ours = false; } return; }
                End(done + " days");
            }
            catch (Exception e) { pending = false; End(null); if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: fast-forward chain - " + e.Message); }
        }
    }
}
