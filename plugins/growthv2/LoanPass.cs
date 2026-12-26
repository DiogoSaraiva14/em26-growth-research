using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Globalization;
using HarmonyLib;

namespace EM26GrowthV2
{
    // Once a month, AI clubs lend benched senior players to a lower-placed club where they would start.
    // The loan itself is the game's (LoanEngine.TryExecuteAILoan): its own checks stay (owner and player willingness, 2 out / 2 in, cooldowns, region).
    public static class LoanPass
    {
        static Func<DataPlayer, float> stars; static Func<DataTeam, List<DataPlayer>> five; static Func<DataTeam, int> place; static Func<DataTeam, bool> dormant;
        static Func<DateTime> today; static Func<string> mine;
        static bool ours; static int month = -1, errs, logged;
        public static void Forget() { month = -1; }

        // benched senior worth lending: young, or good and paid like a starter
        public static bool Eligible(int age, float star, int monthsLeft, int wage, int starterWage, int youngAge, float oldStars, int minMonths, bool unhappy = false)
        {
            return age >= 17 && monthsLeft >= minMonths && (unhappy || age <= youngAge || (star >= oldStars && starterWage > 0 && wage >= starterWage));
        }

        // The game moves mood for the user's club only, so every AI player stayed Happy. Ranks: 3 Irritated, 4 Nervous, 7 Happy.
        public static int MoodStep(int rank, bool starter, bool expects)
        {
            if (starter) return rank < 7 ? Math.Min(2, 7 - rank) : 0;
            return expects && rank > 3 ? -1 : 0;
        }
        static int fell, asks, unhappy;
        static void Morale(DateTime day, DataPlayer p, bool starter, bool expects)
        {
            var mood = p.MentalStatus; var at = p.Attributes;
            if (mood == null || at == null || p.Contract == null || !p.Contract.IsContract) return;
            float loyalty = at.GetValue(AttributeType.Loyalty);
            int step = MoodStep(Mood.Rank((int)mood.CurrentStatus), starter, expects);
            // the loyal take longer to sour
            if (step < 0 && MyRandom.value >= 1f - loyalty / 30f) step = 0;
            if (step < 0) fell++;
            if (step != 0) mood.ShiftStatus(step, MentalChangeReason.MoraleSettling);
            if (starter) { if (p.WantsTransfer && p.WantsTransferReason == TransferRequestReason.MoraleCollapse) p.WantsTransfer = false; return; }
            int rank = Mood.Rank((int)mood.CurrentStatus);
            if (rank <= 4) unhappy++;
            if (rank > 3 || p.WantsTransfer || MyRandom.value >= (20f - loyalty) * Th.G("mood_ask")) return;
            if ((int)MarketBook.MayList(p) != 0 || AiMarketRules.HasActiveNegotiations(p)) return;
            p.WantsTransfer = true; p.WantsTransferReason = TransferRequestReason.MoraleCollapse; p.WantsTransferExpiry = new Il2CppSystem.DateTime(day.AddDays(90).Ticks);
            asks++;
        }

        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            if (Th.G("loan_pass") < 0.5f) return;
            try
            {
                stars = (Func<DataPlayer, float>)Delegate.CreateDelegate(typeof(Func<DataPlayer, float>), AccessTools.Method(a.GetType("RoleStars"), "Of", new[] { typeof(DataPlayer) }));
                five = (Func<DataTeam, List<DataPlayer>>)Delegate.CreateDelegate(typeof(Func<DataTeam, List<DataPlayer>>), AccessTools.Method(a.GetType("AcademyMoves"), "Five"));
                place = (Func<DataTeam, int>)Delegate.CreateDelegate(typeof(Func<DataTeam, int>), AccessTools.Method(a.GetType("SquadNeeds"), "PlaceOf"));
                dormant = (Func<DataTeam, bool>)Delegate.CreateDelegate(typeof(Func<DataTeam, bool>), AccessTools.Method(a.GetType("Dormant"), "Is"));
                today = (Func<DateTime>)Delegate.CreateDelegate(typeof(Func<DateTime>), AccessTools.Method(a.GetType("HomeData"), "Today", Type.EmptyTypes));
                mine = (Func<string>)Delegate.CreateDelegate(typeof(Func<string>), AccessTools.Method(a.GetType("HomeData"), "MyTeamId"));
                // the mod lets AI clubs lend academy players only; our own calls have their own eligibility
                h.Patch(AccessTools.Method(a.GetType("SquadMoves"), "LoanCandidate"), new HarmonyMethod(typeof(LoanPass).GetMethod(nameof(Candidate))));
                h.Patch(AccessTools.Method(a.GetType("StandIns"), "Tick"), null, new HarmonyMethod(typeof(LoanPass).GetMethod(nameof(Day))));
                Plugin.I.Log.LogInfo("growthv2: monthly loan pass hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: loan pass not installed - " + e.Message); }
        }
        public static bool Candidate(ref bool __result) { if (!ours) return true; __result = true; return false; }

        public static void Day()
        {
            try
            {
                if (!Plugin.Apply.Value || CalendarController.Instance?.IsDayInProgress != false) return;
                var day = today(); int m = day.Year * 12 + day.Month;
                if (m == month) return; month = m;   // shortcut: a reload runs the month again; the game's 2-out / 2-in caps still hold
                Run(day);
            }
            catch (Exception e) { Fail(e); }
        }

        static List<DataPlayer> All(DataTeam t)
        {
            var l = new List<DataPlayer>(); var all = t.GetAllPlayers()?.ToArray();
            if (all != null) foreach (var p in all) if (p != null && !p.Retired) l.Add(p);
            return l;
        }

        static void Run(DateTime day)
        {
            var list = DataBase<DataTeams, DataTeam>.List?.TryCast<Il2CppSystem.Collections.Generic.List<DataTeam>>()?.ToArray();
            if (list == null) return;
            var my = mine();
            var clubs = new List<(DataTeam t, int place, List<DataPlayer> five, int squad)>();
            foreach (var t in list)
            {
                if (t == null || t.Id == my || t.IsAcademy || t.IsDisbanded || dormant(t)) continue;
                int at = place(t); if (at <= 0) continue;
                clubs.Add((t, at, five(t), All(t).Count));
            }
            clubs.Sort((x, y) => x.place.CompareTo(y.place));
            var cands = new List<(DataPlayer p, float s, DataTeam own, int place, bool sad)>();
            fell = asks = unhappy = 0; bool moods = Th.G("mood_ai") >= 0.5f;
            foreach (var c in clubs)
            {
                if (moods)
                {
                    float weakest = c.five.Count >= 5 ? c.five.Min(p => stars(p)) : 0f;
                    var starting = new HashSet<string>(c.five.Select(p => p.Id));
                    foreach (var p in All(c.t))
                    {
                        bool starter = starting.Contains(p.Id) || (c.t.MainSquad?.Contains(p.Id) ?? false);
                        try { Morale(day, p, starter, p.Age >= 21 || stars(p) >= weakest); } catch (Exception e) { Fail(e); }
                    }
                }
                if (c.five.Count < 5 || c.squad < 6) continue;
                var wages = c.five.Select(p => p.Contract?.Salary ?? 0).OrderBy(w => w).ToList(); int median = wages[wages.Count / 2];
                var first = new HashSet<string>(c.five.Select(p => p.Id));
                foreach (var p in All(c.t))
                {
                    var k = p.Contract;
                    if (k == null || !k.IsContract || k.TypeContract == TypeContract.LOAN || first.Contains(p.Id) || (c.t.MainSquad?.Contains(p.Id) ?? false)) continue;
                    float s = stars(p) / 4f;
                    bool sad = moods && p.MentalStatus != null && Mood.Rank((int)p.MentalStatus.CurrentStatus) <= 4;
                    if (Eligible(p.Age, s, ContractHelper.GetContractMonthsRemaining(p), k.Salary, median, (int)Th.G("loan_young_age"), Th.G("loan_old_stars"), (int)Th.G("loan_min_months"), sad))
                        cands.Add((p, s, c.t, c.place, sad));
                }
            }
            int done = 0, max = (int)Th.G("loan_per_month"), tried = 0;
            var gave = new Dictionary<string, int>(); var got = new Dictionary<string, int>();
            foreach (var x in cands.OrderByDescending(c => c.sad).ThenByDescending(c => c.s))
            {
                if (done >= max) break;
                gave.TryGetValue(x.own.Id, out var g); if (g >= 2) continue;
                var role = Ledger.RoleOf(x.p); int asked = 0;
                // the closest club below his own where he would start
                foreach (var b in clubs)
                {
                    if (b.place <= x.place || b.squad >= 7) continue;
                    got.TryGetValue(b.t.Id, out var n); if (n >= 1) continue;
                    var same = b.five.Where(p => Ledger.RoleOf(p) == role).ToList();
                    if (b.five.Count >= 5 && (same.Count == 0 || x.s <= same.Min(p => stars(p)) / 4f)) continue;
                    if (WillingnessCalculator.Calculate(x.p, b.t, TypeContract.LOAN, false) < Th.G("loan_will")) continue;
                    if (asked++ >= 8) break;
                    tried++; bool ok;
                    ours = true; try { ok = LoanEngine.TryExecuteAILoan(x.p, b.t, x.own, null); } finally { ours = false; }
                    if (!ok) continue;
                    done++; gave[x.own.Id] = g + 1; got[b.t.Id] = n + 1;
                    DataOffers.Pricelist?.Remove(x.p); DataOffers.ClearPricelistAdded(x.p.Id);
                    Write(day, x.p, x.s, x.own, x.place, b.t, b.place);
                    break;
                }
            }
            if (logged++ < 60) Plugin.I.Log.LogInfo("growthv2: loan pass " + day.ToString("yyyy-MM", CultureInfo.InvariantCulture) + " - " + cands.Count + " eligible, " + tried + " asked, " + done + " loaned");
            if (moods && logged <= 60) Plugin.I.Log.LogInfo("growthv2: morale " + day.ToString("yyyy-MM", CultureInfo.InvariantCulture) + " - " + fell + " fell, " + unhappy + " unhappy on the bench, " + asks + " asked to leave");
        }

        static void Write(DateTime day, DataPlayer p, float s, DataTeam from, int fp, DataTeam to, int tp)
        {
            var c = CultureInfo.InvariantCulture;
            var file = Path.Combine(Plugin.StateDir, "growthv2-loanpass-" + SlotController.CurrentSlot + ".tsv");
            var head = File.Exists(file) ? "" : "date\tplayer\tstars\tage\tfrom\tfrom_place\tto\tto_place\n";
            File.AppendAllText(file, head + string.Join("\t", day.ToString("yyyy-MM-dd", c), p.Id, s.ToString("0.00", c), p.Age, from.Id, fp, to.Id, tp) + "\n");
        }
        static void Fail(Exception e) { if (errs++ < 10) Plugin.I.Log.LogWarning("growthv2: loan pass - " + e.Message); }
    }
}
