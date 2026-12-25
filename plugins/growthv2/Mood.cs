using System;
using HarmonyLib;

namespace EM26GrowthV2
{
    // The game moves mood by adding to the MentalStatusType number, but Irritated (2) and Depressed (3) are numbered the wrong way round:
    // performance 0.80 / 0.75, bar 60% / 30%. A good event on an Irritated player made him Depressed, a bad one on a Depressed player helped him.
    public static class Mood
    {
        public static void Hook(Harmony h)
        {
            try
            {
                var pre = new HarmonyMethod(typeof(Mood).GetMethod(nameof(ShiftPre)));
                h.Patch(AccessTools.Method(typeof(MentalStatus), "ShiftStatus", new[] { typeof(int) }), pre);
                h.Patch(AccessTools.Method(typeof(MentalStatus), "ShiftStatus", new[] { typeof(int), typeof(MentalChangeReason) }), pre);
                h.Patch(AccessTools.Method(typeof(UserEventEngine), "ApplyLockerRoomToxicity"), new HarmonyMethod(typeof(Mood).GetMethod(nameof(ToxicityPre))));
                h.Patch(AccessTools.Method(typeof(MentalStatusExtensions), "GetMentalPercent"), null, new HarmonyMethod(typeof(Mood).GetMethod(nameof(PercentPost))));
                Plugin.I.Log.LogInfo("growthv2: mood order fix hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: mood order fix not installed - " + e.Message); }
        }
        static bool On { get { return Plugin.Apply.Value && Th.Has("mood_fix") && Th.G("mood_fix") >= 0.5f; } }
        // status number <-> place from worst to best; its own inverse
        public static int Rank(int s) { return s == 2 ? 3 : s == 3 ? 2 : s; }
        public static int Step(int s, int delta) { return Rank(Math.Max(0, Math.Min(9, Rank(s) + delta))); }
        // The game's own code still runs and adds delta, so it is given "target - delta". Its history entry, arrow and big-shift date stay right.
        public static void ShiftPre(MentalStatus __instance, int __0)
        {
            try { if (On) __instance._currentStatus = (MentalStatusType)(Step((int)__instance._currentStatus, __0) - __0); }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: mood shift - " + e.Message); }
        }
        // The bar put Irritated (60%) above Nervous (50%), so a step up looked like a step down. 40% sits between Depressed (30%) and Nervous.
        public static void PercentPost(MentalStatusType __0, ref float __result) { if (__0 == MentalStatusType.Irritated && On) __result = 0.4f; }
        // Same as the game's method, except "status < 3" (which skipped Depressed and caught Irritated) goes by rank.
        public static bool ToxicityPre()
        {
            bool started = false;
            try
            {
                if (!On) return true;
                var squad = GlobalValues.DataTeam?.GetMainSquadPlayers(); if (squad == null || squad.Count < 2) return true;
                for (int i = 0; i < squad.Count; i++)
                {
                    var p = squad[i]; if (p?.MentalStatus == null || p.Attributes == null || Rank((int)p.MentalStatus.CurrentStatus) >= 3) continue;
                    float chance = (10f - p.Attributes.GetValue(AttributeType.Conflict)) * 0.003f; if (chance <= 0f) continue;
                    for (int j = 0; j < squad.Count; j++)
                    {
                        var q = squad[j]; if (j == i || q?.MentalStatus == null || (int)q.MentalStatus.CurrentStatus <= 0) continue;
                        if (MyRandom.value < chance) { started = true; q.ApplyMentalShift(-1, MentalChangeReason.LockerRoomToxicity); }
                    }
                }
                return false;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: locker room - " + e.Message); return !started; }
        }
    }
}
