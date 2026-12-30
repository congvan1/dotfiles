"""VNPT HRM personal KPI assignment and evaluation metadata."""

from hrm_client import call_rpc, positive_id

ASSIGNMENT_MODEL = "kpicanhan.phieugiao"
EVALUATION_MODEL = "kpicanhan.danhgiacanhan"
ACTION_COMMANDS = ("kpi-action", "kpi-evaluation-action")
VIEW_COMMANDS = ("kpi-views", "kpi-evaluation-views")
LOOKUP_COMMAND = "kpi-evaluation-find"
DETAIL_COMMANDS = ("kpi-evaluation-form", "kpi-evaluation-kri-views")


def add_commands(commands):
    for action, views, action_id, view_ids, label in (
        ("kpi-action", "kpi-views", 878,
         {"list": 2447, "form": 2448, "search": 2446}, "assignment"),
        ("kpi-evaluation-action", "kpi-evaluation-views", 902,
         {"list": 2480, "search": 2477}, "evaluation"),
    ):
        action_parser = commands.add_parser(action, help=f"Load the KPI {label} action")
        action_parser.add_argument("--action-id", type=positive_id, default=action_id)
        view_parser = commands.add_parser(views, help=f"Load KPI {label} view metadata")
        view_parser.add_argument("--action-id", type=positive_id, default=action_id)
        for view_type, view_id in view_ids.items():
            view_parser.add_argument(f"--{view_type}-id", type=positive_id, default=view_id)

    lookup = commands.add_parser(LOOKUP_COMMAND, help="Find an evaluation record ID")
    lookup.add_argument("--period-id", type=positive_id, default=16)
    lookup.add_argument("--cycle-id", type=positive_id, default=12)

    for command, help_text in (
        ("kpi-evaluation-form", "Load KPI evaluation form metadata"),
        ("kpi-evaluation-kri-views", "Load related KRI list metadata"),
    ):
        detail = commands.add_parser(command, help=help_text)
        detail.add_argument("record_id", type=positive_id)
        detail.add_argument("--period-id", type=positive_id, default=16)
        detail.add_argument("--month", type=int, choices=range(1, 13), default=12)


def run(args, cookie, uid):
    if args.method in ACTION_COMMANDS:
        return call_rpc("/web/action/load", {"action_id": args.action_id}, cookie)

    if args.method in DETAIL_COMMANDS:
        return load_evaluation_detail(args, cookie, uid)

    context = {
        "tz": "Asia/Ho_Chi_Minh",
        "lang": "vi_VN",
        "uid": uid,
        "search_default_group_kyapdunghientai": 1,
        "bsc_tendonvi": "bsc_tendonvi",
    }
    if args.method == LOOKUP_COMMAND:
        context.update(
            tuning_treeview="action_danhgiakpi_xem",
            view_from_action="kpicanhan_danhgiacanhan",
        )
        return call_rpc(
            f"/web/dataset/call_kw/{EVALUATION_MODEL}/search_read",
            {
                "args": [],
                "model": EVALUATION_MODEL,
                "method": "search_read",
                "kwargs": {
                    "domain": [["kyapdung", "=", args.period_id],
                               ["chuky", "=", args.cycle_id]],
                    "fields": ["kyapdung", "chuky"],
                    "context": context,
                },
            },
            cookie,
        )
    views = [[args.list_id, "list"]]
    if args.method == "kpi-views":
        model = ASSIGNMENT_MODEL
        views.append([args.form_id, "form"])
        context.update(
            search_default_group_kyapdung_1=1,
            tuning_treeview="kpicanhan_action_xem_phieugiao",
            view_from_action="kpicanhan_phieugiao",
        )
    else:
        model = EVALUATION_MODEL
        context.update(
            tuning_treeview="action_danhgiakpi_xem",
            view_from_action="kpicanhan_danhgiacanhan",
        )
    views.append([args.search_id, "search"])

    return call_rpc(
        f"/web/dataset/call_kw/{model}/load_views",
        {
            "args": [],
            "model": model,
            "method": "load_views",
            "kwargs": {
                "views": views,
                "options": {"action_id": args.action_id, "toolbar": True,
                            "load_filters": True},
                "context": context,
            },
        },
        cookie,
    )

def load_evaluation_detail(args, cookie, uid):
    context = {
        "tz": "Asia/Ho_Chi_Minh",
        "lang": "vi_VN",
        "uid": uid,
        "params": {"action": 902, "model": EVALUATION_MODEL,
                   "view_type": "list", "menu_id": 2168},
        "bsc_tendonvi": "bsc_tendonvi",
        "tuning_treeview": "action_danhgiakpi_xem",
        "view_from_action": "kpicanhan_danhgiacanhan",
        "auto_search": True,
        "auto_search_model": EVALUATION_MODEL,
        "active_model": EVALUATION_MODEL,
        "active_id": args.record_id,
        "active_ids": [args.record_id],
        "nguoidanhgia": False,
        "kyapdung": args.period_id,
        "chuky": args.month,
        "search_disable_custom_filters": True,
    }
    if args.method == "kpi-evaluation-form":
        model = EVALUATION_MODEL
        views = [[2481, "form"], [False, "search"]]
        options = {"toolbar": True, "load_filters": False}
    else:
        model = "vnpthrmbsckri2_kri"
        views = [[None, "list"]]
        options = {}
        context.update(
            form_view_ref="vnpt_hrm_bsc_kri_khoithammuu.view_vnpthrmbsckri2_kri_formdanhgia",
            tree_view_ref="vnpt_hrm_bsc_kri_khoithammuu.view_vnpthrmbsckri2_kri_treedanhgia",
        )

    return call_rpc(
        f"/web/dataset/call_kw/{model}/load_views",
        {
            "args": [],
            "model": model,
            "method": "load_views",
            "kwargs": {"views": views, "options": options, "context": context},
        },
        cookie,
    )
