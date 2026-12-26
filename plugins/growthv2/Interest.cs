using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using HarmonyLib;

namespace EM26GrowthV2
{
    // Logging only: what the game's own willingness calculation says about each bid and move. Nothing in the game changes.
    // Rows go to emskin/growthv2-interest-<slot>.tsv. "bid" = a club weighing an offer (refused ones included), "deal" and "sign" = a move about to happen.
    public static class Interest
    {
        static Func<DataTeam, int> place; static Func<DataPlayer, float> stars; static Func<DateTime> today;
        static bool hooked; static int errs, rows; static readonly HashSet<string> seen = new HashSet<string>();

        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            if (Th.G("interest_log") < 0.5f) return;
            try
            {
                place = (Func<DataTeam, int>)Delegate.CreateDelegate(typeof(Func<DataTeam, int>), AccessTools.Method(a.GetType("SquadNeeds"), "PlaceOf"));
                stars = (Func<DataPlayer, float>)Delegate.CreateDelegate(typeof(Func<DataPlayer, float>), AccessTools.Method(a.GetType("RoleStars"), "Of", new[] { typeof(DataPlayer) }));
                today = (Func<DateTime>)Delegate.CreateDelegate(typeof(Func<DateTime>), AccessTools.Method(a.GetType("HomeData"), "Today", Type.EmptyTypes));
                if (hooked) return;   // the game methods stay patched when the mod reloads its core
                One(h, AccessTools.Method(typeof(SellingTeamWillingnessCalculator), "Calculate"), nameof(Bid));
                One(h, AccessTools.Method(typeof(AiDealSettlement), "ApplyAIDeal"), nameof(Deal));
                One(h, AccessTools.Method(typeof(ContractEngine), "CreateNewContractPlayer"), nameof(Sign));
                hooked = true;
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: interest log not installed - " + e.Message); }
        }
        static void One(Harmony h, System.Reflection.MethodBase m, string pre)
        {
            if (m == null) { Plugin.I.Log.LogWarning("growthv2: interest log - method for " + pre + " not found"); return; }
            h.Patch(m, new HarmonyMethod(typeof(Interest).GetMethod(pre)));
            Plugin.I.Log.LogInfo("growthv2: interest log hooked (" + pre + ")");
        }

        // (player, selling club, buying club)
        public static void Bid(DataPlayer __0, DataTeam __1, DataTeam __2) => Note("bid", __0, __1, __2, 0, null);
        // (buying club, selling club, player, fee)
        public static void Deal(DataTeam __0, DataTeam __1, DataPlayer __2, int __3) => Note("deal", __2, __1, __0, __3, null);
        public static void Sign(ContractOffer __0)
        {
            try
            {
                var p = DataBase<DataPlayers, DataPlayer>.Get(__0.UserId); if (p == null || p.TeamId == __0.TeamInput) return;   // renewals are not moves
                Note("sign", p, string.IsNullOrEmpty(p.TeamId) ? null : DataBase<DataTeams, DataTeam>.Get(p.TeamId), DataBase<DataTeams, DataTeam>.Get(__0.TeamInput), __0.TransferPrice, __0);
            }
            catch (Exception e) { Fail(e); }
        }

        static void Note(string kind, DataPlayer p, DataTeam from, DataTeam to, int fee, ContractOffer offer)
        {
            try
            {
                if (p == null || to == null) return;
                var day = today().Date; var key = kind + "|" + p.Id + "|" + to.Id + "|" + day.Year + "-" + day.Month;
                lock (seen) { if (seen.Count > 100000) seen.Clear(); if (!seen.Add(key)) return; }
                int now = p.Contract != null ? p.Contract.Salary : 0;
                // without a real offer, ask about the same salary he has now
                offer ??= new ContractOffer(new Il2CppSystem.DateTime(day.Ticks), 12, p, to.Id, now);
                float will = PlayerPersonalWillingnessCalculator.Calculate(p, to, offer);
                var c = CultureInfo.InvariantCulture;
                var file = Path.Combine(Plugin.StateDir, "growthv2-interest-" + SlotController.CurrentSlot + ".tsv");
                var head = File.Exists(file) ? "" : "date\tkind\tplayer\tnick\tstars\tage\tfrom\tfrom_place\tto\tto_place\tfee\tsalary_now\tsalary_offer\twillingness\n";
                File.AppendAllText(file, head + string.Join("\t", day.ToString("yyyy-MM-dd", c), kind, p.Id, (p.Nick ?? "").Replace('\t', ' '), (stars(p) / 4f).ToString("0.00", c), p.Age,
                    from?.Id ?? "", from != null ? place(from) : 0, to.Id, place(to), fee, now, offer.Salary, will.ToString("0.0000", c)) + "\n");
                if (++rows == 1) Plugin.I.Log.LogInfo("growthv2: interest log writing (" + kind + ", willingness " + will.ToString("0.00", c) + ")");
            }
            catch (Exception e) { Fail(e); }
        }
        static void Fail(Exception e) { if (errs++ < 10) Plugin.I.Log.LogWarning("growthv2: interest log - " + e.Message); }
    }
}
