using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;

namespace EM26GrowthV2
{
    //  1. no academy, the player's included, loans players out, to anyone (they can still loan in); loans already running finish
    // 2 and 3 are for AI academies only:
    //  2. graduation: at acad_grad_stars, or past acad_grad_age, the parent gives a first-team place, or after acad_grad_days the player asks to leave and is listed
    //  3. a prospect too good for the academy asks to leave before that
    // Promotion, requests and listings are the mod's own calls, so its market decides who buys.
    public static class AcademyAsk
    {
        static Func<DataPlayer, float> stars; static Func<DataTeam, List<DataPlayer>> five; static Func<DataPlayer, DateTime, bool> ask; static Func<DataPlayer, DateTime, bool, bool> list;
        static Func<IEnumerable<DataPlayer>, DataPlayer> mentor; static Func<DataPlayer, DataTeam, bool> takes; static Func<string> mine;
        static int logged, banned;
        // clubs whose loan the ban refused: they look for a stand-in instead (how a club that cannot sign on long terms fills a hole)
        static readonly HashSet<string> wanting = new HashSet<string>(); static readonly Dictionary<string, DateTime> took = new Dictionary<string, DateTime>(); static DateTime lastDay;
        static Func<List<DataPlayer>> freeAgents; static Func<DataPlayer, DataTeam, DateTime, bool> sign; static Func<DateTime> today;
        // worth a 2-month stand-in: clearly better than the weakest starter of his role, not above what the club could attract
        public static bool StandInFits(float star, float weakestSameRole, float teamMean, float over) { return star >= weakestSameRole + over && star <= teamMean + 0.75f; }
        // stars in real stars; the club's weakest starter of the same role (99 = none), the mean of the other academy players
        public static bool Wants(float star, float weakestStarter, float academyMean, int age, float over, float above)
        {
            // shortcut: the age band keeps out the academy's older player; widen it if a 24+ prospect ever matters
            return age >= 17 && age <= 23 && (star >= weakestStarter + over || star >= academyMean + above);
        }
        // the academy's older player (mentor) is let be, unless he is good enough to graduate on stars
        public static bool Graduates(float star, int age, bool isMentor, float atStars, int pastAge)
        {
            return star >= atStars - 0.001f || (!isMentor && age > pastAge);
        }
        static bool On(string k) { return Plugin.Apply.Value && Th.G(k) >= 0.5f; }

        public static void Hook(Harmony h, System.Reflection.Assembly a)
        {
            try
            {
                stars = (Func<DataPlayer, float>)Delegate.CreateDelegate(typeof(Func<DataPlayer, float>), AccessTools.Method(a.GetType("RoleStars"), "Of", new[] { typeof(DataPlayer) }));
                five = (Func<DataTeam, List<DataPlayer>>)Delegate.CreateDelegate(typeof(Func<DataTeam, List<DataPlayer>>), AccessTools.Method(a.GetType("AcademyMoves"), "Five"));
                ask = (Func<DataPlayer, DateTime, bool>)Delegate.CreateDelegate(typeof(Func<DataPlayer, DateTime, bool>), AccessTools.Method(a.GetType("Negotiations"), "AskOutForPay"));
                list = (Func<DataPlayer, DateTime, bool, bool>)Delegate.CreateDelegate(typeof(Func<DataPlayer, DateTime, bool, bool>), AccessTools.Method(a.GetType("SquadMoves"), "List"));
                mentor = (Func<IEnumerable<DataPlayer>, DataPlayer>)Delegate.CreateDelegate(typeof(Func<IEnumerable<DataPlayer>, DataPlayer>), AccessTools.Method(a.GetType("AiIdentity"), "Mentor"));
                takes = (Func<DataPlayer, DataTeam, bool>)Delegate.CreateDelegate(typeof(Func<DataPlayer, DataTeam, bool>), AccessTools.Method(a.GetType("AiIdentity"), "Takes"));
                mine = (Func<string>)Delegate.CreateDelegate(typeof(Func<string>), AccessTools.Method(a.GetType("HomeData"), "MyTeamId"));
                h.Patch(AccessTools.Method(a.GetType("AcademyMoves"), "Week"), null, new HarmonyMethod(typeof(AcademyAsk).GetMethod(nameof(Post))));
                Plugin.I.Log.LogInfo("growthv2: academy graduation and transfer requests hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: academy rules not installed - " + e.Message); return; }
            try
            {
                var si = a.GetType("StandIns");
                freeAgents = (Func<List<DataPlayer>>)Delegate.CreateDelegate(typeof(Func<List<DataPlayer>>), AccessTools.Method(si, "FreeAgents"));
                sign = (Func<DataPlayer, DataTeam, DateTime, bool>)Delegate.CreateDelegate(typeof(Func<DataPlayer, DataTeam, DateTime, bool>), AccessTools.Method(si, "Sign"));
                today = (Func<DateTime>)Delegate.CreateDelegate(typeof(Func<DateTime>), AccessTools.Method(a.GetType("HomeData"), "Today", Type.EmptyTypes));
                h.Patch(AccessTools.Method(si, "Tick"), null, new HarmonyMethod(typeof(AcademyAsk).GetMethod(nameof(StandInDay))));
                Plugin.I.Log.LogInfo("growthv2: stand-ins for refused loans hooked");
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: stand-ins for refused loans not installed - " + e.Message); }
            // each loan path on its own, so one that is missing does not take the others with it
            var ml = AccessTools.Method(a.GetType("SquadMoves"), "List");
            Ban(h, "mod loan listing", ml, nameof(ModList), null);
            Ban(h, "offers to your listed players", AccessTools.Method(typeof(LoanEngine), "AITeamCanAffordLoan"), nameof(Afford), null);
            Ban(h, "your loan offers", AccessTools.Method(typeof(ContractEngine), "CreateTransferOffer"), nameof(Offer), null);
            Ban(h, "the offer window", AccessTools.Method(typeof(TransferOfferPopup), "CreateOffer"), nameof(Popup), null);
            Ban(h, "your stand-in loans", AccessTools.Method(a.GetType("StandIns"), "CanMine"), null, nameof(StandIn));
            Ban(h, "game loan listing", AccessTools.Method(typeof(DataOffers), "MarkPricelistLoanListing"), nameof(Mark), null);
            Ban(h, "AI loan negotiation", AccessTools.Method(typeof(LoanEngine), "SilentAILoanNegotiation"), nameof(Deal), null);
            Ban(h, "AI loan execution", AccessTools.Method(typeof(LoanEngine), "TryExecuteAILoan"), nameof(Deal), null);
            Ban(h, "AI loan fallback", AccessTools.Method(typeof(LoanEngine), "TryGetLoanFallback"), nameof(Fallback), null);
        }
        static void Ban(Harmony h, string what, System.Reflection.MethodBase m, string pre, string post)
        {
            try
            {
                if (m == null) throw new Exception("method not found");
                h.Patch(m, pre == null ? null : new HarmonyMethod(typeof(AcademyAsk).GetMethod(pre)), post == null ? null : new HarmonyMethod(typeof(AcademyAsk).GetMethod(post)));
                Plugin.I.Log.LogInfo("growthv2: academy loan ban on the " + what);
            }
            catch (Exception e) { Plugin.I.Log.LogWarning("growthv2: academy loan ban NOT on the " + what + " - " + e.Message); }
        }

        static bool Academy(string teamId)
        {
            if (string.IsNullOrEmpty(teamId)) return false;
            var t = DataBase<DataTeams, DataTeam>.Get(teamId); return t != null && t.IsAcademy;
        }
        // is this team an AI club's academy
        static bool AiAcademy(string teamId)
        {
            if (string.IsNullOrEmpty(teamId)) return false;
            var t = DataBase<DataTeams, DataTeam>.Get(teamId); if (t == null || !t.IsAcademy) return false;
            var owner = DataTeam.ResolveOwningClub(t); var my = mine?.Invoke();
            return teamId != my && (owner == null || owner.Id != my);
        }
        static bool Banned(DataPlayer p)
        {
            try
            {
                if (!On("acad_loan_ban") || p == null || !Academy(p.TeamId)) return false;
                if (banned++ < 10) Plugin.I.Log.LogInfo("growthv2: academy loan stopped - " + p.Nick + " (" + p.TeamId + ")");
                return true;
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: academy loan ban - " + e.Message); return false; }
        }
        public static bool ModList(DataPlayer __0, bool __2, ref bool __result) { if (!__2 || !Banned(__0)) return true; __result = false; return false; }
        public static bool Afford(DataPlayer __1, ref bool __result) { if (!Banned(__1)) return true; __result = false; return false; }
        public static bool Offer(DataUser __0, TypeContract __1) { return __1 != TypeContract.LOAN || __0 == null || !Banned(DataBase<DataPlayers, DataPlayer>.Get(__0.Id)); }
        // counter-offers and your own loan listings go through the window without CreateTransferOffer: stop here, before anything is withdrawn
        public static bool Popup(TransferOfferPopup __instance)
        {
            try { var u = __instance._user; return __instance._typeContract != TypeContract.LOAN || u == null || !Banned(DataBase<DataPlayers, DataPlayer>.Get(u.Id)); }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: offer window - " + e.Message); return true; }
        }
        public static void StandIn(DataPlayer __0, ref string __1, bool __2, ref bool __result)
        {
            if (__result && __2 && Banned(__0)) { __result = false; __1 = "Academies don't loan players out."; }
        }
        public static bool Mark(string __0)
        {
            var p = string.IsNullOrEmpty(__0) ? null : DataBase<DataPlayers, DataPlayer>.Get(__0);
            if (!Banned(p)) return true;
            Unlist(p); return false;   // the game put him on the price list just before this call
        }
        public static bool Deal(DataPlayer __0, DataTeam __1, ref bool __result) { if (!Banned(__0)) return true; Wanting(__1); __result = false; return false; }
        public static bool Fallback(DataTeam __0, DataPlayer __1, ref bool __result) { if (!Banned(__1)) return true; Wanting(__0); __result = false; return false; }
        static void Wanting(DataTeam t) { if (t != null && !t.IsAcademy && t.Id != mine?.Invoke()) wanting.Add(t.Id); }

        // between fast-forward runs, once a day: one stand-in upgrade per refused club, at most every 90 days
        public static void StandInDay()
        {
            try
            {
                if (wanting.Count == 0 || !On("standin_loans") || CalendarController.Instance?.IsDayInProgress != false) return;
                var day = today(); if (day == lastDay) return; lastDay = day;
                var free = freeAgents();
                foreach (var id in wanting.ToArray())
                {
                    wanting.Remove(id);
                    var t = DataBase<DataTeams, DataTeam>.Get(id); if (t == null || (took.TryGetValue(id, out var d) && day >= d && (day - d).TotalDays < 90)) continue;
                    var starters = five(t); if (starters.Count < 5 || All(t).Count >= 7) continue;
                    float mean = starters.Average(p => stars(p)) / 4f;
                    var weak = starters.GroupBy(p => Ledger.RoleOf(p)).ToDictionary(g => g.Key, g => g.Min(p => stars(p)) / 4f);
                    var pick = free.Where(p => weak.TryGetValue(Ledger.RoleOf(p), out var w) && StandInFits(stars(p) / 4f, w, mean, Th.G("standin_over")) && takes(p, t))
                                   .OrderByDescending(p => stars(p)).FirstOrDefault();
                    if (pick == null || !sign(pick, t, day)) continue;
                    free.Remove(pick); took[id] = day;
                    if (logged++ < 80) Plugin.I.Log.LogInfo("growthv2: stand-in instead of a loan - " + pick.Nick + " (" + (stars(pick) / 4f).ToString("0.00") + " stars) to " + id);
                }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: stand-ins - " + e.Message); }
        }

        static List<DataPlayer> All(DataTeam t)
        {
            var l = new List<DataPlayer>(); var all = t.GetAllPlayers()?.ToArray();
            if (all != null) foreach (var p in all) if (p != null && !p.Retired) l.Add(p);
            return l;
        }

        // when each graduate was first left without a place; on disk so the clock survives a restart
        static Dictionary<string, long> since; static string sinceFile;
        static Dictionary<string, long> Since()
        {
            int slot = -1; try { slot = Convert.ToInt32(AccessTools.Method(Core.Growth, "Slot").Invoke(null, null)); } catch { }
            var f = Path.Combine(Plugin.StateDir, "growthv2-grad-" + slot + ".tsv");
            if (since != null && f == sinceFile) return since;
            since = new Dictionary<string, long>(); sinceFile = f;
            if (File.Exists(f)) foreach (var l in File.ReadAllLines(f)) { var x = l.Split('\t'); if (x.Length == 2 && long.TryParse(x[1], out var t)) since[x[0]] = t; }
            return since;
        }
        public static void Forget() { since = null; wanting.Clear(); took.Clear(); lastDay = default(DateTime); }
        static void Keep() { File.WriteAllLines(sinceFile, since.Select(kv => kv.Key + "\t" + kv.Value)); }

        static void Unlist(DataPlayer p)
        {
            DataOffers.Pricelist?.Remove(p); DataOffers.ClearPricelistAdded(p.Id); DataOffers.PricelistLoanListings?.Remove(p.Id);
        }

        public static void Post(DataTeam __0, DataTeam __1, DateTime __2)
        {
            try
            {
                if (!Plugin.Apply.Value || !AiAcademy(__1.Id)) return;
                var young = All(__1); var starters = five(__0);
                if (young.Count == 0) return;
                // a loan listing made before the ban, or by a path the ban does not reach, is withdrawn
                if (On("acad_loan_ban")) foreach (var p in young) if (DataOffers.IsPricelistLoanListing(p.Id) && !DataOffers.HasActiveNegotiations(p)) Unlist(p);
                if (starters.Count < 5) return;
                // same role only (rifler, AWPer, IGL, support, lurker): a low-star support or IGL must not be judged against a rifler
                var weakestByRole = starters.GroupBy(p => Ledger.RoleOf(p)).ToDictionary(g => g.Key, g => g.Min(p => stars(p)) / 4f);
                int squad = All(__0).Count, pool = young.Count; var left = new List<DataPlayer>();
                var old = mentor(young)?.Id;
                foreach (var p in young)
                {
                    var c = p.Contract;
                    if (c == null || c.TypeContract == TypeContract.LOAN || DataOffers.HasActiveNegotiations(p)) continue;
                    float s = stars(p) / 4f;
                    if (!On("acad_grad") || !Graduates(s, p.Age, p.Id == old, Th.G("acad_grad_stars"), (int)Th.G("acad_grad_age"))) { left.Add(p); continue; }
                    float bar = weakestByRole.TryGetValue(Ledger.RoleOf(p), out var w) ? w : starters.Min(x => stars(x)) / 4f;
                    var seen = Since();
                    if (squad < 7 && s >= bar && p.Age >= 17 && (pool > 5 || (pool == 5 && s >= Th.G("acad_grad_stars") - 0.001f)) && takes(p, __0))   // the top talent may leave an academy of five
                    {
                        if (DataOffers.IsInPriceList(p)) Unlist(p);
                        __1.RemoveUser(p); __0.AddUser(p); p.WantsTransfer = false; squad++; pool--; if (seen.Remove(p.Id)) Keep();
                        if (logged++ < 80) Plugin.I.Log.LogInfo("growthv2: graduation - " + p.Nick + " (" + s.ToString("0.00") + " stars, " + p.Age + ") up from " + __1.Id + " to " + __0.Id);
                        continue;
                    }
                    if (!seen.TryGetValue(p.Id, out var ticks) || ticks > __2.Ticks) { seen[p.Id] = ticks = __2.Ticks; Keep(); }
                    if ((__2 - new DateTime(ticks)).TotalDays < Th.G("acad_grad_days")) continue;
                    if (!p.WantsTransfer) ask(p, __2);
                    if (DataOffers.IsInPriceList(p)) continue;
                    bool put = list(p, __2, false);
                    if (put && logged++ < 80) Plugin.I.Log.LogInfo("growthv2: graduation - no place for " + p.Nick + " (" + s.ToString("0.00") + " stars, " + p.Age + ") at " + __0.Id + (put ? ", listed" : ", not listed"));
                }
                if (!On("acad_ask") || left.Count < 2 || (squad < 7 && young.Count > 5)) return;   // the club can still call him up: the mod's promotion decides
                foreach (var p in left)
                {
                    if (p.WantsTransfer || DataOffers.IsInPriceList(p)) continue;
                    float weakest = weakestByRole.TryGetValue(Ledger.RoleOf(p), out var w) ? w : 99f;
                    float s = stars(p) / 4f, mean = left.Where(x => x.Id != p.Id).Average(x => stars(x)) / 4f;
                    bool form = Th.G("acad_ask_rating") > 0 && p.Age <= 23 && Ledger.Standouts(p.Id, __1.Id) >= 2;
                    if ((!form && !Wants(s, weakest, mean, p.Age, Th.G("acad_ask_over"), Th.G("acad_ask_above"))) || !ask(p, __2)) continue;
                    bool listed = list(p, __2, false);
                    if (logged++ < 80) Plugin.I.Log.LogInfo("growthv2: academy request - " + p.Nick + " (" + s.ToString("0.00") + " stars, " + p.Age + ") asks to leave " + __1.Id + (listed ? ", listed" : ", not listed"));
                }
            }
            catch (Exception e) { if (Ctx.Errs++ < 20) Plugin.I.Log.LogWarning("growthv2: academy rules - " + e.Message); }
        }
    }
}
