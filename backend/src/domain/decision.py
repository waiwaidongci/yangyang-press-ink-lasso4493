"""Handoff criterion for 胶印油墨调配字段选择."""


RULE = {"metric": 'holdout_density_mae', "operator": '<=', "threshold": 0.2,
        "success_action": 'publish_ink_adjustment_channels', "fallback_action": 'recheck_ink_drawdown_signals'}

# A corrected batch prints on the surviving old test items once they re-meet the
# original threshold; without surviving old items the press stays stopped.
REVALIDATED_ACTIONS = {"success_action": "print_with_surviving_channels",
                       "fallback_action": "keep_press_stopped"}


def handoff(result):
    revalidation = result.get("revalidation")
    if revalidation is None:
        value = result["metrics"][RULE["metric"]]
        eligible = value <= RULE["threshold"]
        actions = RULE
        scope = "full_selection"
    else:
        value = revalidation["holdout_density_mae"]
        eligible = revalidation["printable"]
        actions = REVALIDATED_ACTIONS
        scope = "surviving_channels"
    return {
        **RULE, "observed": value, "eligible": eligible, "scope": scope,
        "action": actions["success_action"] if eligible else actions["fallback_action"],
        "review_ids": [row["id"] for row in result["records"] if row["review"]],
    }
