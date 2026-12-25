using System;
using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;

namespace EM26GrowthV2
{
    // ClubPlan.MoveNo asks "is this a step down?" only when the buyer is exactly one ranking band lower (buyer == seller + 1);
    // two or more bands lower fell through to "no objection". Higher and equal bands have returned by then, so ">=" is all it needs.
    public static class StepDown
    {
        static int patched;
        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            if (!Plugin.Apply.Value || Th.G("step_fix") < 0.5f) return;
            try
            {
                patched = 0;
                h.Patch(AccessTools.Method(a.GetType("ClubPlan"), "MoveNo"), transpiler: new HarmonyMethod(typeof(StepDown).GetMethod(nameof(AnyLower))));
                if (patched == 1) Plugin.I.Log.LogInfo("growthv2: step-down fix hooked"); else Plugin.I.Log.LogWarning("growthv2: step-down fix - found " + patched + " places, expected 1; left as it was");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: step-down fix not installed - " + e.Message); }
        }
        // "x + 1; branch if not equal" becomes "x + 1; branch if less"
        public static IEnumerable<CodeInstruction> AnyLower(IEnumerable<CodeInstruction> src)
        {
            var l = new List<CodeInstruction>(src); var at = new List<int>();
            for (int i = 2; i < l.Count; i++)
                if (l[i - 2].opcode == OpCodes.Ldc_I4_1 && l[i - 1].opcode == OpCodes.Add && (l[i].opcode == OpCodes.Bne_Un || l[i].opcode == OpCodes.Bne_Un_S)) at.Add(i);
            patched = at.Count;
            if (at.Count == 1) l[at[0]].opcode = OpCodes.Blt;
            return l;
        }
    }
}
