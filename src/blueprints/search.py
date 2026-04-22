from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify
from main import parse_state_input
from blueprints.extensions import trends
search_bp = Blueprint('search', __name__)


@search_bp.route("/search", methods=["GET"])
def search():
    return render_template(
        "search.html",
        username=session.get("username"),
        can_manage_searches='username' in session
    )


@search_bp.route("/search/reset", methods=["GET"])
def search_reset():
    """Reset all filters and redirect back to search."""
    trends.clear_all_filters()
    trends.analyze_data()
    return redirect(url_for('search.search'))


@search_bp.route("/api/search", methods=["POST"])
def api_search():
    # Force JSON parsing and fallback to an empty dict if it fails
    data = request.get_json(silent=True) or {}
    
    # Grab the choice
    user_choice = str(data.get("menu_choice", "")) 
    action = data.get("action")
    
    if action == "show_commodities":
        commodities = trends.get_unique_commodities()
        return jsonify({"type": "list", "title": "Available Commodities", "data": commodities})

    if user_choice == "1":
        return jsonify({"type": "summary", "title": "All Commodities Summary", "data": trends.get_summary_data()})
    elif user_choice == "2":
        return jsonify({"type": "table", "title": "Top Growing Commodities", "data": trends.get_top_growing_data(5)})
    elif user_choice == "3":   
        return jsonify({"type": "table", "title": "Top Declining Commodities", "data": trends.get_declining_data(5)})
    elif user_choice == "4":
        commodity_name = data.get("commodity_name", "").strip()
        commodity_data = trends.get_commodity_data(commodity_name)
        if commodity_data:
            return jsonify({"type": "commodity", "title": commodity_name.upper(), "data": commodity_data})
        else:
            return jsonify({"type": "text", "result": f"No data found for '{commodity_name}'"})
    elif user_choice == "5":
        commodities_str = data.get("compare_commodities", "").strip()
        commodities = [c.strip() for c in commodities_str.split(",") if c.strip()]
        compare_data = trends.get_compare_data(commodities)
        if compare_data:
            return jsonify({"type": "compare", "title": "Commodity Comparison", "data": compare_data})
        else:
            return jsonify({"type": "text", "result": "No data found for specified commodities"})
    elif user_choice == "6":
        try:
            start = int(data.get("start_year") or 2018)
            end = int(data.get("end_year") or 2025)
            trends.set_year_range(start, end)
            return jsonify({"type": "text", "result": trends.analyze_data()})
        except ValueError:
            return jsonify({"type": "text", "result": "Error: Please enter valid numbers for years."})
    elif user_choice == "7":
        state_input = data.get("state_input", "")
        trends.set_state_filter(parse_state_input(state_input))
        return jsonify({"type": "text", "result": trends.analyze_data()})

    return jsonify({"type": "text", "result": "No data."})

#------------testing apis---------------#
@search_bp.route("/api/trends")
def api_trends():
    """
    Use this to test the api end point of trends
    RETURN :: json with trend data
    takes out all of the "dead data"
    """
    return jsonify(trends.get_trends_data())

@search_bp.route("/api/trends/top")
def api_top():
    """
    Use this to test api endpoint of the top trends
    """
    return jsonify(trends.get_top_growing_data(5))

@search_bp.route("/api/trends/declining")
def api_declining():
    return jsonify(trends.get_declining_data(5))

@search_bp.route("/api/trends/<commodity>")
def api_commodity(commodity):
    data = trends.get_commodity_data(commodity)
    if not data:
        return jsonify({"error": f"'{commodity}' not found"}), 404
    return jsonify(data)

@search_bp.route("/api/commodities")
def api_commodities():
    return jsonify(trends.get_unique_commodities())




# ------------ search -------------- #
# @app.route("/search", methods=["GET", "POST"])
# def search():
#     commodities = trends.get_unique_commodities()
#     chart_data = None
#     chart_type = "line"
#     title = ""

#     if request.method == "POST":
#         choice = request.form.get("menu_choice")
#         chart_type = request.form.get("chart_type", "line")

#         if choice == "2":
#             chart_data = trends.get_top_growing_data(10)
#             title = "Top Growing Commodities"
#             chart_type = "bar"

#         elif choice == "3":
#             chart_data = trends.get_declining_data(10)
#             title = "Top Declining Commodities"
#             chart_type = "bar"

#         elif choice == "4":
#             commodity = request.form.get("commodity_name", "").upper()
#             chart_data = trends.get_commodity_data(commodity)
#             title = commodity

#         elif choice == "5":
#             c1 = request.form.get("commodity1", "").upper()
#             c2 = request.form.get("commodity2", "").upper()
#             chart_data = trends.get_compare_data([c1, c2])
#             title = f"{c1} vs {c2}"

#     return render_template("test_search.html",
#         commodities=commodities,
#         chart_data=chart_data,
#         chart_type=chart_type,
#         title=title
#     )


# testing each chart type 
@search_bp.route("/test-chart/", defaults={"search_item": None})
@search_bp.route("/test-chart/<search_item>")
def test_chart(search_item):
    """
    This can be used for testing + learning the charts.js 
    (DO NOT KEEP IN FINAL PRODUCTION!)
    """
    if not search_item:
        search_item = request.args.get('search_item', 'HEMP')
    search_item = search_item.upper()
    start_year = request.args.get('start', type=int)
    end_year = request.args.get('end', type=int)
    chart_type = request.args.get('chart_type', 'line')
    data = trends.get_commodity_data(search_item, start_year, end_year)
    commodities = trends.get_unique_commodities()
    return render_template("test_chart.html", data=data, start_year=start_year, end_year=end_year, chart_type=chart_type, commodities=commodities)

@search_bp.route("/test-chart/top/<direction>")
def test_chart_top(direction):
    """
    This can be used for testing + learning the charts.js 
    (DO NOT KEEP IN FINAL PRODUCTION!)
    """
    if direction == 'growing':
        data = trends.get_top_growing_data(10)
        title = "Top Growing Commodities"
    else:
        data = trends.get_declining_data(10)
        title = "Top Declining Commodities"
    chart_type = request.args.get('chart_type', 'bar')
    commodities = trends.get_unique_commodities()
    return render_template("test_chart_top.html", data=data, title=title, chart_type=chart_type, commodities=commodities)

@search_bp.route("/test-chart/compare")
def test_chart_compare():
    """
    This can be used for testing + learning the charts.js 
    (DO NOT KEEP IN FINAL PRODUCTION!)
    """
    commodity1 = request.args.get('commodity1', '').upper()
    commodity2 = request.args.get('commodity2', '').upper()
    
    commodities_input = [c for c in [commodity1, commodity2] if c]
    chart_type = request.args.get('chart_type', 'line')
    data = trends.get_compare_data(commodities_input) if commodities_input else []
    commodities = trends.get_unique_commodities()
    
    return render_template("test_chart_compare.html", 
        data=data, 
        chart_type=chart_type, 
        commodities=commodities,
        commodity1=commodity1,
        commodity2=commodity2
    )


