using System;
using HarmonyLib;

namespace EM26GrowthV2
{
    // WSM Framework (EM26.Framework.dll) takes any "four DE groups, then single-elimination playoffs" event for its own 32-team format
    // and holds the playoffs until 16 teams are in, giving up after 45 calls. iamgri's gsl4x4-se8 sends only 8 teams, so it waits 45 days.
    // The 32-team format opens its playoffs with 8 pairs, the 8-team one with 4: only the first may be recognised.
    public static class StallFix
    {
        static bool on, said;
        // called once per core generation; the Framework assembly stays the same, so it is patched once
        public static void Hook(Harmony h, System.Reflection.Assembly modCore)
        {
            if (on) return;
            try
            {
                var t = AccessTools.TypeByName("EM26.Framework.Formats.TournamentFormats");
                if (t == null) { Plugin.I.Log.LogInfo("growthv2: WSM Framework not loaded - no playoff stall to fix"); return; }
                var m = AccessTools.Method(t, "TryInferPersistedFourGroupFormat");
                if (m == null) { Plugin.I.Log.LogWarning("growthv2: playoff stall fix not installed - TryInferPersistedFourGroupFormat not found"); return; }
                h.Patch(m, null, new HarmonyMethod(typeof(StallFix).GetMethod(nameof(Post)))); on = true;
                Plugin.I.Log.LogInfo("growthv2: playoff stall fix hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: playoff stall fix not installed - " + e.Message); }
        }
        public static void Post(DataTournament tournament, ref bool __result)
        {
            if (!__result) return;
            try
            {
                if (!Plugin.Apply.Value || !Th.Has("stall_fix") || Th.G("stall_fix") < 0.5f) return;
                if (tournament.Stages[1].GetStageBucket(0, 0)?.Pairs?.Count == 8) return;
                __result = false;
                if (!said) { said = true; Plugin.I.Log.LogInfo("growthv2: playoff stall fix - " + tournament.Name + " is not a 32-team event, its playoffs are not held (logged once)"); }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: playoff stall fix - " + e.Message); }
        }
    }
}
