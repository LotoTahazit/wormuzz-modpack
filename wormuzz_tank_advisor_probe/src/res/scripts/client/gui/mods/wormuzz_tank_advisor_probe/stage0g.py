# -*- coding: utf-8 -*-
"""Stage 0G — vehicle random-stats model (pure, no PII, no network)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

STATUS_OK = u'ok'
STATUS_PARTIAL = u'partial'
STATUS_LOADING = u'loading'
STATUS_UNAVAILABLE = u'unavailable'
STATUS_ERROR = u'error'

MODE_RANDOM = u'random'
MODE_TOTAL = u'total'
MODE_OTHER = u'other'
MODE_UNKNOWN = u'unknown'

COMBINE_CONFIRMED = u'confirmed'
COMBINE_PARTIAL = u'partial'
COMBINE_UNKNOWN = u'unknown'

# WG 2.3.1 evidence (scripts.pkg):
# ItemsRequester.getVehicleDossier(vehCD, databaseID=None) → local cache only
#   __getVehicleDossierDescr → dossiers.getVehicleDossier(vehCD) [sync getCacheValue]
# VehicleDossierStats.getRandomStats() → RandomStatsBlock (random battles only)
# getTotalStats() is a different block — never substitute as random.
# Assist: getDamageAssistedEfficiency = (radio+track)/battlesVer2 (proven sum).
SOURCE_VEHICLE_DOSSIER_RANDOM = u'ItemsRequester.getVehicleDossier+getRandomStats'

# Field | Source getter | Mode | Unit | Status
AVAILABILITY_MATRIX = (
    (u'battles', u'getBattlesCount', u'random', u'count', u'AVAILABLE'),
    (u'wins', u'getWinsCount', u'random', u'count', u'AVAILABLE'),
    (u'losses', u'getLossesCount', u'random', u'count', u'AVAILABLE'),
    (u'draws', u'getDrawsCount', u'random', u'count', u'AVAILABLE'),
    (u'win_rate', u'wins*100/battles', u'random', u'percent', u'AVAILABLE'),
    (u'damage_total', u'getDamageDealt', u'random', u'hp', u'AVAILABLE'),
    (u'damage_avg', u'damage_total/battles', u'random', u'hp/battle', u'AVAILABLE'),
    (u'frags_total', u'getFragsCount', u'random', u'count', u'AVAILABLE'),
    (u'frags_avg', u'frags_total/battles', u'random', u'count/battle', u'AVAILABLE'),
    (u'survived', u'getSurvivedBattlesCount', u'random', u'count', u'AVAILABLE'),
    (u'survival_rate', u'survived*100/battles', u'random', u'percent', u'AVAILABLE'),
    (u'spotted_total', u'getSpottedEnemiesCount', u'random', u'count', u'AVAILABLE'),
    (u'spotted_avg', u'spotted_total/battles', u'random', u'count/battle', u'AVAILABLE'),
    (u'assist_radio_total', u'getDamageAssistedRadio', u'random', u'hp', u'AVAILABLE'),
    (u'assist_track_total', u'getDamageAssistedTrack', u'random', u'hp', u'AVAILABLE'),
    (u'assist_stun_total', u'getDamageAssistedStun', u'random', u'hp', u'AVAILABLE'),
    (u'assist_total', u'radio+track (client efficiency)', u'random', u'hp', u'AVAILABLE'),
    (u'assist_avg', u'assist_total/battles', u'random', u'hp/battle', u'AVAILABLE'),
    (u'blocked_total', u'getDamageBlockedByArmor', u'random', u'hp', u'AVAILABLE'),
    (u'blocked_avg', u'blocked_total/battles', u'random', u'hp/battle', u'AVAILABLE'),
    (u'shots', u'getShotsCount', u'random', u'count', u'AVAILABLE'),
    (u'hits', u'getHitsCount', u'random', u'count', u'AVAILABLE'),
    (u'hit_rate', u'hits*100/shots', u'random', u'percent', u'AVAILABLE'),
    (u'piercings', u'getPierced', u'random', u'count', u'AVAILABLE'),
    (u'capture_points', u'getCapturePoints', u'random', u'points', u'AVAILABLE'),
    (u'defense_points', u'getDroppedCapturePoints', u'random', u'points', u'AVAILABLE'),
    (u'xp_total', u'getXP', u'random', u'xp', u'AVAILABLE'),
    (u'xp_avg', u'xp_total/battles', u'random', u'xp/battle', u'AVAILABLE'),
    (u'max_xp', u'getMaxXp', u'random', u'xp', u'AVAILABLE'),
    (u'max_damage', u'getMaxDamage', u'random', u'hp', u'AVAILABLE'),
    (u'max_frags', u'getMaxFrags', u'random', u'count', u'AVAILABLE'),
    (u'last_battle_time', u'getGlobalStats.getLastBattleTime', u'global', u'unix_ts', u'AVAILABLE'),
    (u'stats_mode', u'getRandomStats block', u'random', u'enum', u'AVAILABLE'),
    (u'source_status', u'local dossier cache', u'n/a', u'enum', u'AVAILABLE'),
    (u'damage_received', u'getDamageReceived', u'random', u'hp', u'AVAILABLE'),
)

_PII_MARKERS = (
    u'accountdbid', u'databaseid', u'playerdbid', u'sessionid', u'token',
    u'nickname=', u'clandbname', u'realname',
)

_FORBIDDEN_MUTATORS = (
    u'requestdossier', u'updatedossier', u'setdossier', u'writedossier',
    u'submit', u'resetdossier', u'fetchurl', u'http', u'urllib',
)

_FORBIDDEN_NETWORK = (
    u'bigworld.fetchurl', u'urllib', u'requests.', u'httplib', u'wgapi',
)


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        try:
            return unicode(str(v))
        except Exception:
            return u''


def _safe_int(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _safe_float(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def safe_rate(numerator, denominator):
    """numerator / denominator; None if den missing/zero or num missing."""
    num = _safe_float(numerator)
    den = _safe_float(denominator)
    if num is None or den is None or den == 0.0:
        return None
    return num / den


def safe_percent(numerator, denominator):
    r = safe_rate(numerator, denominator)
    if r is None:
        return None
    return r * 100.0


def round_pct_for_log(value):
    if value is None:
        return None
    try:
        # Python 2.7 banker's round is awkward; use fixed 2-decimal truncate-style
        x = float(value)
        return float(int(x * 100.0 + 0.5)) / 100.0
    except Exception:
        return None


def derive_draws(battles, wins, losses, draws=None):
    if draws is not None:
        return _safe_int(draws)
    b = _safe_int(battles)
    w = _safe_int(wins)
    l = _safe_int(losses)
    if b is None or w is None or l is None:
        return None
    d = b - w - l
    if d < 0:
        return None
    return d


def derive_losses(battles, wins, losses=None, draws=None):
    if losses is not None:
        return _safe_int(losses)
    b = _safe_int(battles)
    w = _safe_int(wins)
    d = _safe_int(draws)
    if b is None or w is None or d is None:
        return None
    l = b - w - d
    if l < 0:
        return None
    return l


def combine_assist_radio_track(radio, track, stun=None):
    """
    Confirmed client combination for getDamageAssistedEfficiency:
    radio + track (stun NOT included).
    """
    r = _safe_int(radio)
    t = _safe_int(track)
    if r is None and t is None:
        return None, COMBINE_UNKNOWN, u'assist_components_missing'
    if r is None or t is None:
        return None, COMBINE_PARTIAL, u'assist_component_partial'
    return r + t, COMBINE_CONFIRMED, u'radio_plus_track_client_efficiency'


def empty_assist(reason=u''):
    return {
        u'radio_total': None,
        u'track_total': None,
        u'stun_total': None,
        u'combined_total': None,
        u'combined_avg': None,
        u'combination_status': COMBINE_UNKNOWN,
        u'reason': reason or u'',
    }


def build_vehicle_stats_model(raw, error=None, status=None):
    """
    Build normalized vehicle_stats from extracted scalar dict.
    raw keys are counters already read; no client objects retained.
    """
    if error:
        return {
            u'status': STATUS_ERROR,
            u'mode': MODE_UNKNOWN,
            u'source': u'',
            u'battles': None,
            u'wins': None,
            u'losses': None,
            u'draws': None,
            u'win_rate': None,
            u'damage_total': None,
            u'damage_avg': None,
            u'frags_total': None,
            u'frags_avg': None,
            u'survived': None,
            u'survival_rate': None,
            u'spotted_total': None,
            u'spotted_avg': None,
            u'assist': empty_assist(u'error'),
            u'blocked_total': None,
            u'blocked_avg': None,
            u'shots': None,
            u'hits': None,
            u'hit_rate': None,
            u'piercings': None,
            u'capture_points': None,
            u'defense_points': None,
            u'xp_total': None,
            u'xp_avg': None,
            u'damage_received': None,
            u'records': {u'max_xp': None, u'max_damage': None, u'max_frags': None},
            u'last_battle_time': None,
            u'reason': _as_text(error)[:96],
            u'network_request': u'no',
            u'cache_mutation': u'no',
            u'account_scope': u'self',
            u'vehicle_scope': u'selected',
        }

    if not isinstance(raw, dict):
        return build_vehicle_stats_model({}, error=u'bad_raw', status=STATUS_ERROR)

    st = status or raw.get(u'status')
    if st in (STATUS_LOADING, STATUS_UNAVAILABLE):
        model = build_vehicle_stats_model({}, error=None)
        model[u'status'] = st
        model[u'reason'] = _as_text(raw.get(u'reason') or st)[:96]
        model[u'mode'] = _as_text(raw.get(u'mode') or MODE_UNKNOWN)
        model[u'source'] = _as_text(raw.get(u'source') or u'')
        return model

    mode = _as_text(raw.get(u'mode') or MODE_UNKNOWN)
    reason = _as_text(raw.get(u'reason') or u'')
    # Hard rule: counters from total block must be labeled total, never silent random
    if raw.get(u'block_kind') == u'total' and mode == MODE_RANDOM:
        return build_vehicle_stats_model({}, error=u'total_not_substituted_for_random')

    battles = _safe_int(raw.get(u'battles'))
    wins = _safe_int(raw.get(u'wins'))
    losses = derive_losses(battles, wins, raw.get(u'losses'), raw.get(u'draws'))
    draws = derive_draws(battles, wins, losses, raw.get(u'draws'))

    damage_total = _safe_int(raw.get(u'damage_total'))
    frags_total = _safe_int(raw.get(u'frags_total'))
    survived = _safe_int(raw.get(u'survived'))
    spotted_total = _safe_int(raw.get(u'spotted_total'))
    shots = _safe_int(raw.get(u'shots'))
    hits = _safe_int(raw.get(u'hits'))
    piercings = _safe_int(raw.get(u'piercings'))
    blocked_total = _safe_int(raw.get(u'blocked_total'))
    xp_total = _safe_int(raw.get(u'xp_total'))
    damage_received = _safe_int(raw.get(u'damage_received'))
    capture_points = _safe_int(raw.get(u'capture_points'))
    defense_points = _safe_int(raw.get(u'defense_points'))

    radio = _safe_int(raw.get(u'assist_radio_total'))
    track = _safe_int(raw.get(u'assist_track_total'))
    stun = _safe_int(raw.get(u'assist_stun_total'))
    combined, comb_st, comb_reason = combine_assist_radio_track(radio, track, stun)

    if st is None:
        if battles is None:
            st = STATUS_PARTIAL
            reason = reason or u'battles_missing'
        else:
            st = STATUS_OK
            reason = reason or u'ok'

    assist = {
        u'radio_total': radio,
        u'track_total': track,
        u'stun_total': stun,
        u'combined_total': combined,
        u'combined_avg': safe_rate(combined, battles),
        u'combination_status': comb_st,
        u'reason': comb_reason,
    }

    return {
        u'status': st,
        u'mode': mode,
        u'source': _as_text(raw.get(u'source') or SOURCE_VEHICLE_DOSSIER_RANDOM)[:96],
        u'battles': battles,
        u'wins': wins,
        u'losses': losses,
        u'draws': draws,
        u'win_rate': safe_percent(wins, battles),
        u'damage_total': damage_total,
        u'damage_avg': safe_rate(damage_total, battles),
        u'frags_total': frags_total,
        u'frags_avg': safe_rate(frags_total, battles),
        u'survived': survived,
        u'survival_rate': safe_percent(survived, battles),
        u'spotted_total': spotted_total,
        u'spotted_avg': safe_rate(spotted_total, battles),
        u'assist': assist,
        u'blocked_total': blocked_total,
        u'blocked_avg': safe_rate(blocked_total, battles),
        u'shots': shots,
        u'hits': hits,
        u'hit_rate': safe_percent(hits, shots),
        u'piercings': piercings,
        u'capture_points': capture_points,
        u'defense_points': defense_points,
        u'xp_total': xp_total,
        u'xp_avg': safe_rate(xp_total, battles),
        u'damage_received': damage_received,
        u'records': {
            u'max_xp': _safe_int(raw.get(u'max_xp')),
            u'max_damage': _safe_int(raw.get(u'max_damage')),
            u'max_frags': _safe_int(raw.get(u'max_frags')),
        },
        u'last_battle_time': _safe_int(raw.get(u'last_battle_time')),
        u'reason': reason[:96],
        u'network_request': u'no',
        u'cache_mutation': u'no',
        u'account_scope': u'self',
        u'vehicle_scope': u'selected',
    }


def format_stage0g_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(u'vehicle_stats_summary status=unavailable mode=unknown source= battles=None reason=no_model')
        return lines
    assist = model.get(u'assist') or {}
    records = model.get(u'records') or {}
    lines.append(
        u'vehicle_stats_summary status=%s mode=%s source=%s battles=%s wins=%s losses=%s draws=%s win_rate=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'mode'),
            _as_text(model.get(u'source'))[:64],
            model.get(u'battles'),
            model.get(u'wins'),
            model.get(u'losses'),
            model.get(u'draws'),
            round_pct_for_log(model.get(u'win_rate')),
            _as_text(model.get(u'reason'))[:48],
        )
    )
    lines.append(
        u'vehicle_stats_combat damage_total=%s damage_avg=%s frags_total=%s frags_avg=%s survived=%s survival_rate=%s' % (
            model.get(u'damage_total'),
            model.get(u'damage_avg'),
            model.get(u'frags_total'),
            model.get(u'frags_avg'),
            model.get(u'survived'),
            round_pct_for_log(model.get(u'survival_rate')),
        )
    )
    lines.append(
        u'vehicle_stats_assist radio_total=%s track_total=%s stun_total=%s combined_total=%s combined_avg=%s combination_status=%s reason=%s' % (
            assist.get(u'radio_total'),
            assist.get(u'track_total'),
            assist.get(u'stun_total'),
            assist.get(u'combined_total'),
            assist.get(u'combined_avg'),
            assist.get(u'combination_status'),
            _as_text(assist.get(u'reason'))[:48],
        )
    )
    lines.append(
        u'vehicle_stats_accuracy shots=%s hits=%s hit_rate=%s piercings=%s' % (
            model.get(u'shots'),
            model.get(u'hits'),
            round_pct_for_log(model.get(u'hit_rate')),
            model.get(u'piercings'),
        )
    )
    lines.append(
        u'vehicle_stats_other spotted_total=%s spotted_avg=%s blocked_total=%s blocked_avg=%s capture=%s defense=%s xp_avg=%s damage_received=%s' % (
            model.get(u'spotted_total'),
            model.get(u'spotted_avg'),
            model.get(u'blocked_total'),
            model.get(u'blocked_avg'),
            model.get(u'capture_points'),
            model.get(u'defense_points'),
            model.get(u'xp_avg'),
            model.get(u'damage_received'),
        )
    )
    lines.append(
        u'vehicle_stats_records max_xp=%s max_damage=%s max_frags=%s last_battle_time=%s' % (
            records.get(u'max_xp'),
            records.get(u'max_damage'),
            records.get(u'max_frags'),
            model.get(u'last_battle_time'),
        )
    )
    lines.append(
        u'vehicle_stats_provenance account_scope=%s vehicle_scope=%s mode=%s network_request=%s cache_mutation=%s' % (
            model.get(u'account_scope') or u'self',
            model.get(u'vehicle_scope') or u'selected',
            model.get(u'mode'),
            model.get(u'network_request') or u'no',
            model.get(u'cache_mutation') or u'no',
        )
    )
    return lines


def log_has_pii(text):
    t = _as_text(text).lower().replace(u'_', u'').replace(u'-', u'')
    for m in _PII_MARKERS:
        if m in t:
            return True
    return False


def is_forbidden_stats_mutator_name(name):
    n = _as_text(name).lower().replace(u'_', u'')
    for b in _FORBIDDEN_MUTATORS:
        if b.replace(u'_', u'') in n:
            return True
    return False


def source_mentions_network(text):
    t = _as_text(text).lower()
    for b in _FORBIDDEN_NETWORK:
        if b in t:
            return True
    return False
