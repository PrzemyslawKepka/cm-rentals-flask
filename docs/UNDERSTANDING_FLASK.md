# Understanding Flask: A Guide for Data Scientists

**For:** Developers with Streamlit/data background learning Flask
**Last Updated:** After December 2025 refactoring

---

## Table of Contents

1. [Flask for Data Scientists](#flask-for-data-scientists)
2. [Core Flask Concepts Explained](#core-flask-concepts-explained)
3. [How This App Works (Step by Step)](#how-this-app-works-step-by-step)
4. [Request Lifecycle Visualization](#request-lifecycle-visualization)
5. [Streamlit vs Flask Comparison](#streamlit-vs-flask-comparison)
6. [Common Patterns Reference](#common-patterns-reference)
7. [Debugging & Troubleshooting](#debugging--troubleshooting)

---

## Flask for Data Scientists

If you're coming from data/analytics background, here's Flask explained in familiar terms:

### Think of Flask Like This:

| Concept | Data Science Equivalent | Explanation |
|---------|------------------------|-------------|
| **Flask App** | Jupyter Kernel | The runtime environment that handles requests |
| **Routes** | Function definitions | Each route is a function that processes specific inputs |
| **Blueprints** | Python modules/packages | Group related routes together (like grouping functions in a module) |
| **Templates** | Report templates | HTML files with placeholders for dynamic data |
| **Request** | Function arguments | Data coming from the user (query params = kwargs) |
| **Response** | Function return value | What you send back to the user |
| **app.config** | Global configuration dict | Like pandas display options or sklearn parameters |
| **app.extensions** | Singleton instances | Like a cached database connection you reuse |

### Key Mental Model Shift

**Streamlit:**
```
User Action → Script reruns top-to-bottom → UI updates
```

**Flask:**
```
User Request (URL) → Specific function runs → HTML returned → Done
```

In Streamlit, the entire script is reactive. In Flask, **each URL calls one function**, processes data, and returns HTML. No reruns, no reactivity—just function calls.

---

## Core Flask Concepts Explained

### 1. What is a Blueprint?

**Simple Explanation:**
A blueprint is a **collection of routes** that you can group together and register with the app.

**Data Science Analogy:**
Think of it like a module with related functions:

```python
# In data science, you might have:
# preprocessing.py
def clean_data(): ...
def normalize(): ...

# models.py
def train_model(): ...
def predict(): ...

# In Flask, you have:
# main blueprint (views.py)
@bp.route("/")           # Like a function for homepage
@bp.route("/listing")    # Like a function for listings
```

**Why Use Blueprints?**
- **Organization**: Keep related routes together
- **Modularity**: Can register/unregister blueprints
- **Namespace**: Avoid route name conflicts

**In This App:**

```python
# flask_app/views.py
bp = Blueprint("main", __name__)  # Create blueprint named "main"

@bp.route("/")  # Define route on the blueprint
def index():
    return render_template("index.html")

@bp.route("/listing/<slug>")  # Another route on same blueprint
def listing_detail(slug):
    return render_template("listing_detail.html")

# flask_app/__init__.py
app.register_blueprint(main_bp, url_prefix='/')  # Register it with the app
```

**The Blueprint Pattern:**
```
Blueprint (views.py)
  ├── Route: / → index()
  ├── Route: /listing/<slug> → listing_detail(slug)
  └── Registered with app in __init__.py
```

You could have multiple blueprints:
- `main_bp` for user-facing pages
- `api_bp` for API endpoints
- `admin_bp` for admin pages

Each blueprint is independent and can be enabled/disabled separately.

---

### 2. What are Views (Routes)?

**Simple Explanation:**
A view is a **Python function that handles a specific URL**. When a user visits a URL, Flask calls the corresponding view function.

**Data Science Analogy:**
Like a function that processes input and returns output:

```python
# Data Science
def calculate_statistics(data):
    mean = data.mean()
    return {"mean": mean}

# Flask View
@app.route("/stats")
def stats():
    data = get_data()
    mean = data.mean()
    return render_template("stats.html", mean=mean)
```

**Anatomy of a View:**

```python
@bp.route("/listing/<slug>")  # 1. URL pattern (with parameter)
def listing_detail(slug):      # 2. Function name + parameters
    # 3. Get dependencies
    service = _property_service()

    # 4. Process data
    listing = service.get_property_by_slug(slug)
    if not listing:
        abort(404)  # Return error if not found

    # 5. Prepare data for template
    map_data = build_map_html([listing], ...)

    # 6. Render and return HTML
    return render_template(
        "listing_detail.html",
        listing=listing,
        map_html=map_data["body"]
    )
```

**Key Points:**
- **One URL → One Function**: Each route maps to exactly one view function
- **Function parameters**: Come from URL (`<slug>`) or query params (`request.args`)
- **Return value**: Usually rendered HTML, but can be JSON, redirect, etc.

---

### 3. The Application Factory Pattern

**Simple Explanation:**
Instead of creating the Flask app at module level, you create it inside a function. This allows creating multiple app instances with different configs.

**Data Science Analogy:**
Like creating a model with different hyperparameters:

```python
# Instead of this (fixed model):
model = RandomForestClassifier(n_estimators=100)

# Do this (factory pattern):
def create_model(n_estimators=100, max_depth=None):
    return RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth
    )

# Can create different instances
dev_model = create_model(n_estimators=10)      # Fast for testing
prod_model = create_model(n_estimators=1000)   # Accurate for prod
```

**In This App:**

```python
# flask_app/__init__.py
def create_app(config_name: str = None) -> Flask:
    """Factory function that creates configured Flask app."""

    # 1. Load environment
    load_dotenv()

    # 2. Create Flask instance
    app = Flask(__name__, ...)

    # 3. Load configuration based on environment
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    config_class = get_config(config_name)
    app.config.from_object(config_class)

    # 4. Initialize services (like database connections)
    property_service = PropertyService(...)
    app.extensions['property_service'] = property_service

    # 5. Register blueprints (add routes)
    app.register_blueprint(main_bp, url_prefix='/')
    app.register_blueprint(errors_bp)

    # 6. Set up context processors (global template variables)
    @app.context_processor
    def inject_globals():
        return {
            "property_service": property_service,
            "current_year": datetime.now(timezone.utc).year,
        }

    # 7. Return configured app
    return app
```

**Benefits:**
- **Testing**: Create test app with test database
- **Multiple environments**: Dev, staging, prod configs
- **Clean startup**: All initialization in one place

---

### 4. Request and Response Flow

**Data Science Analogy:**
Think of it like a function call:

```python
# Data Science
def process_data(input_data, filters=None):  # Input from caller
    # Process
    result = apply_filters(input_data, filters)
    # Return
    return result  # Output to caller

# Flask
@app.route("/")  # URL is the "function name"
def index():
    # Input from request (query params)
    price_min = request.args.get("price_min")

    # Process
    filtered = service.filter_properties(min_price=price_min)

    # Output (HTML instead of data)
    return render_template("index.html", properties=filtered)
```

**Request Object (`request`):**
Flask's request object contains everything about the incoming HTTP request:

```python
from flask import request

# Query parameters (from ?price_min=5000&status=Free)
price_min = request.args.get("price_min")         # "5000"
statuses = request.args.getlist("status")         # ["Free"]

# URL parameters (from /listing/<slug>)
@app.route("/listing/<slug>")
def detail(slug):  # slug comes from URL

# Form data (from POST forms)
username = request.form.get("username")

# Headers
content_type = request.headers.get("Content-Type")

# Method
if request.method == "POST":
    ...
```

---

### 5. Templates and Rendering

**Simple Explanation:**
Templates are HTML files with placeholders that get filled with data.

**Data Science Analogy:**
Like a report template with f-strings or placeholders:

```python
# Data Science
template = "The mean is {mean:.2f} and std is {std:.2f}"
report = template.format(mean=data.mean(), std=data.std())

# Flask (Jinja2)
# Template: "The mean is {{ mean|round(2) }}"
return render_template("report.html", mean=data.mean())
```

**Jinja2 Syntax:**

```html
<!-- Variables: {{ }} -->
<h1>{{ listing.title }}</h1>
<p>Price: {{ listing.price|number_format }} THB</p>

<!-- Conditionals: {% if %} -->
{% if listing.price > 10000 %}
  <span class="expensive">High price</span>
{% else %}
  <span class="affordable">Good deal</span>
{% endif %}

<!-- Loops: {% for %} -->
{% for property in properties %}
  <div class="property">
    <h2>{{ property.title }}</h2>
    <p>{{ property.price }} THB</p>
  </div>
{% endfor %}

<!-- Template inheritance -->
{% extends "base.html" %}

{% block content %}
  <!-- Page-specific content -->
{% endblock %}
```

**Template Inheritance:**

```html
<!-- base.html - The layout -->
<!DOCTYPE html>
<html>
<head>
  <title>{% block title %}My App{% endblock %}</title>
</head>
<body>
  <header>...</header>

  {% block content %}
    <!-- Child templates fill this -->
  {% endblock %}

  <footer>...</footer>
</body>
</html>

<!-- index.html - Specific page -->
{% extends "base.html" %}

{% block title %}Homepage{% endblock %}

{% block content %}
  <h1>Welcome!</h1>
  <!-- This goes into base.html's content block -->
{% endblock %}
```

---

### 6. Configuration Management

**Simple Explanation:**
Centralized place for all app settings, with different configs for dev/prod.

**Data Science Analogy:**

```python
# Like having different configs for experiments
DEV_CONFIG = {
    "n_estimators": 10,      # Fast for testing
    "max_depth": 3,
    "verbose": True
}

PROD_CONFIG = {
    "n_estimators": 1000,    # Accurate for production
    "max_depth": None,
    "verbose": False
}

# Flask does this with classes:
class DevelopmentConfig:
    DEBUG = True
    SUPABASE_URL = os.getenv("SUPABASE_URL")

class ProductionConfig:
    DEBUG = False
    SUPABASE_URL = os.getenv("SUPABASE_URL_PROD")
```

**How It Works:**

```python
# flask_app/config.py
class Config:
    """Base configuration - shared settings."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key')
    SUPABASE_URL = os.environ.get('SUPABASE_URL')

class DevelopmentConfig(Config):
    """Dev-specific settings."""
    DEBUG = True

class ProductionConfig(Config):
    """Prod-specific settings."""
    DEBUG = False

# flask_app/__init__.py
def create_app(config_name='development'):
    app = Flask(__name__)

    # Load config based on environment
    config = get_config(config_name)
    app.config.from_object(config)

    # Access config anywhere
    debug_mode = app.config.get('DEBUG')
    url = app.config.get('SUPABASE_URL')
```

---

## How This App Works (Step by Step)

Let's trace **exactly** what happens when you run the app and visit a page.

### Startup Sequence

```
1. User runs: python wsgi.py
   ↓
2. wsgi.py imports create_app() and calls it
   ↓
3. create_app() in __init__.py:
   a. Loads .env variables
   b. Creates Flask app instance
   c. Loads configuration (dev/prod)
   d. Creates PropertyService (connects to Supabase)
   e. Stores service in app.extensions
   f. Registers blueprints:
      - main_bp (homepage, listings)
      - errors_bp (404, 500 handlers)
   g. Sets up context processors (global template vars)
   h. Returns configured app
   ↓
4. App is now running and listening on http://localhost:5000
```

### Request Handling: Homepage Visit

**User visits: `http://localhost:5000/`**

```
1. Browser sends GET request to /
   ↓
2. Flask routing system matches "/" to bp.route("/") in views.py
   ↓
3. Flask calls index() function:

   def index():
       # Step 1: Get service from app extensions
       service = _property_service()  # Gets from app.extensions['property_service']

       # Step 2: Fetch all properties from Supabase
       all_properties = service.list_properties()
       # Returns: List[Property] (cached for 5 minutes)

       # Step 3: Get price range for filter defaults
       price_min, price_max = _get_price_range(all_properties)
       # Returns: (3000, 25000) for example

       # Step 4: Get default location (map center)
       default_location = service.get_default_location()
       # Returns: DefaultLocation(lat=18.796, lon=98.979)

       # Step 5: Parse query parameters (filters from URL)
       query_min = _parse_int(request.args.get("price_min"))  # None on first visit
       query_max = _parse_int(request.args.get("price_max"))  # None on first visit
       selected_statuses = request.args.getlist("status")     # [] on first visit

       # Step 6: Validate inputs
       query_min = _validate_price(query_min, 0, 1000000)  # Still None
       query_max = _validate_price(query_max, 0, 1000000)  # Still None

       # Step 7: Filter properties
       filtered_properties = service.filter_properties(
           min_price=query_min or price_min,  # Uses default price_min
           max_price=query_max or price_max,  # Uses default price_max
           statuses=selected_statuses         # Empty, so no filtering
       )
       # Returns: all properties (no filters applied on first visit)

       # Step 8: Build detail URLs for each property
       detail_urls = {
           prop.slug: url_for("main.listing_detail", slug=prop.slug)
           for prop in filtered_properties
       }
       # Returns: {"luxury-condo-123": "/listing/luxury-condo-123", ...}

       # Step 9: Build map HTML
       map_data = build_map_html(
           filtered_properties,
           property_service=service,
           default_location=default_location,
           detail_url_by_slug=detail_urls,
       )
       # Returns: {
       #   "head": "<link rel='stylesheet'...>",  # CSS/JS for <head>
       #   "body": "<div id='map'...>"             # Map HTML for <body>
       # }

       # Step 10: Get status options for checkboxes
       status_options = sorted({
           prop.status_label
           for prop in all_properties
           if prop.status_label
       })
       # Returns: ["Free rooms", "Full", "TBD"]

       # Step 11: Render template with all data
       return render_template(
           "index.html",
           map_head=map_data["head"],
           map_html=map_data["body"],
           properties=filtered_properties,
           status_options=status_options,
           selected_statuses=selected_statuses,
           price_min=price_min,
           price_max=price_max,
           selected_price_min=query_min or price_min,
           selected_price_max=query_max or price_max,
       )
       # Jinja2 processes index.html, replacing {{ variables }}
       # Returns final HTML string
   ↓
4. Flask sends HTML response to browser
   ↓
5. Browser renders the page
```

### Request Handling: User Applies Filters

**User changes price filter and clicks "Apply"**

**Form submits to: `http://localhost:5000/?price_min=5000&price_max=15000&status=Free+rooms`**

```
1. Browser sends GET request with query parameters
   ↓
2. Flask routes to index() again (same function!)
   ↓
3. index() runs again, but NOW:

   # Step 5: Parse query parameters
   query_min = _parse_int(request.args.get("price_min"))  # 5000 (from URL)
   query_max = _parse_int(request.args.get("price_max"))  # 15000 (from URL)
   selected_statuses = request.args.getlist("status")     # ["Free rooms"]

   # Step 7: Filter properties (now WITH filters)
   filtered_properties = service.filter_properties(
       min_price=5000,           # User's choice
       max_price=15000,          # User's choice
       statuses=["Free rooms"]   # User's choice
   )
   # Returns: Only properties matching criteria

   # Step 9: Build map with FILTERED properties
   map_data = build_map_html(filtered_properties, ...)
   # Map now shows only filtered results

   # Step 11: Render template with filtered data
   return render_template("index.html", ...)
   ↓
4. Browser receives new HTML with filtered results
   ↓
5. Browser renders updated page
```

**Key Insight:**
The same `index()` function handles both:
- Initial page load (no filters)
- Filtered results (with query params)

The function checks `request.args` to see if filters are present.

---

### Request Handling: Detail Page Visit

**User clicks "See details" button**

**Browser navigates to: `http://localhost:5000/listing/luxury-condo-123`**

```
1. Browser sends GET request to /listing/luxury-condo-123
   ↓
2. Flask matches URL pattern "/listing/<slug>" to listing_detail(slug)
   ↓
3. Flask calls listing_detail("luxury-condo-123"):

   def listing_detail(slug):  # slug = "luxury-condo-123"
       # Step 1: Get service
       service = _property_service()

       # Step 2: Find property by slug
       listing = service.get_property_by_slug("luxury-condo-123")
       # Checks cache first (fast!), then searches if not cached

       # Step 3: Handle not found
       if not listing:
           abort(404)  # Triggers 404 error handler

       # Step 4: Get default location
       default_location = service.get_default_location()

       # Step 5: Build detail URL for this property
       detail_urls = {
           listing.slug: url_for("main.listing_detail", slug=listing.slug)
       }

       # Step 6: Build map (single property, highlighted)
       map_data = build_map_html(
           [listing],              # Just this one property
           property_service=service,
           default_location=default_location,
           detail_url_by_slug=detail_urls,
           highlighted_slug=listing.slug,  # Special highlighting
           height="500px"
       )

       # Step 7: Render detail template
       return render_template(
           "listing_detail.html",
           listing=listing,        # Single Property object
           map_head=map_data["head"],
           map_html=map_data["body"],
       )
   ↓
4. Browser receives HTML for detail page
   ↓
5. Browser renders detail page with single property info
```

---

## Request Lifecycle Visualization

```
┌─────────────────────────────────────────────────────────────┐
│                    User Browser                             │
│  User clicks link or submits form                           │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                 HTTP Request                                │
│  GET /listing/luxury-condo-123                              │
│  Headers: User-Agent, Accept, etc.                          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Flask Application                              │
│  1. Receives request                                        │
│  2. Matches URL to route                                    │
│  3. Extracts URL parameters (slug = "luxury-condo-123")     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Blueprint (views.py)                           │
│  @bp.route("/listing/<slug>")                               │
│  def listing_detail(slug):                                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│           View Function Execution                           │
│  ┌─────────────────────────────────────────────┐            │
│  │ 1. Get PropertyService from app.extensions  │            │
│  └──────────────────┬──────────────────────────┘            │
│                     ▼                                        │
│  ┌─────────────────────────────────────────────┐            │
│  │ 2. Call service.get_property_by_slug(slug)  │            │
│  │    - Check cache first                      │            │
│  │    - Fetch from database if needed          │            │
│  └──────────────────┬──────────────────────────┘            │
│                     ▼                                        │
│  ┌─────────────────────────────────────────────┐            │
│  │ 3. Build map HTML                           │            │
│  │    - Create Folium map                      │            │
│  │    - Add marker                             │            │
│  │    - Extract HTML components                │            │
│  └──────────────────┬──────────────────────────┘            │
│                     ▼                                        │
│  ┌─────────────────────────────────────────────┐            │
│  │ 4. Render template                          │            │
│  │    - Load listing_detail.html               │            │
│  │    - Replace {{ listing.title }}, etc.      │            │
│  │    - Generate final HTML                    │            │
│  └──────────────────┬──────────────────────────┘            │
│                     ▼                                        │
│  ┌─────────────────────────────────────────────┐            │
│  │ 5. Return HTML string                       │            │
│  └──────────────────┬──────────────────────────┘            │
└─────────────────────┼────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│               HTTP Response                                 │
│  Status: 200 OK                                             │
│  Content-Type: text/html                                    │
│  Body: <html>...</html>                                     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                User Browser                                 │
│  Receives HTML and renders page                             │
└─────────────────────────────────────────────────────────────┘
```

**Time Breakdown (typical request):**
- Flask routing: < 1ms
- View function: 5-50ms (depending on cache)
  - Service call: 1-30ms (cached vs uncached)
  - Map building: 2-10ms
  - Template rendering: 2-10ms
- Total: 10-100ms per request

---

## Streamlit vs Flask Comparison

### Execution Model

**Streamlit:**
```python
# map.py - Runs TOP TO BOTTOM on every interaction

import streamlit as st

# 1. Load data (runs every time, but cached)
df = load_data()

# 2. Create filters (runs every time)
price_filter = st.slider("Price", min=df.price.min(), max=df.price.max())

# 3. Filter data (runs every time)
filtered = df[df.price.between(*price_filter)]

# 4. Display (runs every time)
st.map(filtered)
```

**Flask:**
```python
# views.py - Only runs WHEN URL IS VISITED

@bp.route("/")
def index():
    # Runs ONLY when user visits /
    # Does NOT rerun when user changes filters
    # User must submit form to trigger new request

    df = load_data()
    price_min = request.args.get("price_min")  # From URL
    filtered = df[df.price >= price_min] if price_min else df
    return render_template("index.html", data=filtered)
```

### State Management

**Streamlit:**
```python
# State persists between reruns
if 'counter' not in st.session_state:
    st.session_state.counter = 0

if st.button("Increment"):
    st.session_state.counter += 1  # Persists across reruns

st.write(f"Count: {st.session_state.counter}")
```

**Flask:**
```python
# No automatic state - must use sessions or database
from flask import session

@app.route("/increment")
def increment():
    if 'counter' not in session:
        session['counter'] = 0

    session['counter'] += 1  # Stored in cookie
    return f"Count: {session['counter']}"
```

### Data Passing

**Streamlit:**
```python
# Direct variable access
df = load_data()
st.dataframe(df)  # Pass directly to widget
```

**Flask:**
```python
# Via template rendering
df = load_data()
return render_template("page.html", data=df.to_dict('records'))

# In template:
# {% for row in data %}
#   <tr><td>{{ row.name }}</td></tr>
# {% endfor %}
```

### URL Handling

**Streamlit:**
```python
# Query params read manually
params = st.experimental_get_query_params()
price = params.get("price", [None])[0]
```

**Flask:**
```python
# Built-in request object
price = request.args.get("price")  # Much simpler!
```

---

## Common Patterns Reference

### Pattern 1: Accessing Services

```python
# Get service from app extensions
def _property_service() -> PropertyService:
    """Helper to get PropertyService from Flask app."""
    service = current_app.extensions.get('property_service')
    if not service:
        raise RuntimeError("Service not configured")
    return service

# Use in views
@bp.route("/")
def index():
    service = _property_service()
    properties = service.list_properties()
    ...
```

**Why:**
- Services are created once at startup (`create_app()`)
- Stored in `app.extensions` for reuse
- `current_app` gives access to the Flask app from anywhere

---

### Pattern 2: Query Parameter Handling

```python
# Parse and validate user inputs
@bp.route("/")
def index():
    # Get from URL query string
    price_min = request.args.get("price_min")      # String or None
    price_max = request.args.get("price_max")      # String or None
    statuses = request.args.getlist("status")      # List of strings

    # Parse to correct types
    price_min = _parse_int(price_min)  # int or None
    price_max = _parse_int(price_max)  # int or None

    # Validate ranges
    price_min = _validate_price(price_min, 0, 1000000)
    price_max = _validate_price(price_max, 0, 1000000)

    # Use in filtering
    filtered = service.filter_properties(
        min_price=price_min,
        max_price=price_max,
        statuses=statuses
    )
```

---

### Pattern 3: Error Handling

```python
@bp.route("/listing/<slug>")
def listing_detail(slug):
    listing = service.get_property_by_slug(slug)

    # Handle not found
    if not listing:
        abort(404)  # Triggers 404 error handler

    # Continue if found
    return render_template("detail.html", listing=listing)

# Error handler (in errors.py)
@errors_bp.app_errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404
```

---

### Pattern 4: URL Generation

```python
# Generate URLs dynamically (don't hardcode!)

# In Python
detail_url = url_for("main.listing_detail", slug="luxury-condo-123")
# Returns: "/listing/luxury-condo-123"

# In templates
<a href="{{ url_for('main.index') }}">Home</a>
# Renders: <a href="/">Home</a>

<a href="{{ url_for('main.listing_detail', slug=property.slug) }}">Details</a>
# Renders: <a href="/listing/luxury-condo-123">Details</a>
```

**Why:**
- If you change route URL, all links update automatically
- Works with blueprint prefixes
- Handles URL encoding

---

### Pattern 5: Template Rendering

```python
# Pass data to template
@bp.route("/")
def index():
    properties = service.list_properties()

    return render_template(
        "index.html",              # Template file
        properties=properties,      # Variable name in template
        price_min=3000,
        price_max=25000,
        title="Chiang Mai Rentals"
    )

# In template (index.html):
# <h1>{{ title }}</h1>
# {% for prop in properties %}
#   <div>{{ prop.title }} - {{ prop.price }} THB</div>
# {% endfor %}
```

---

## Debugging & Troubleshooting

### Enable Debug Mode

```python
# wsgi.py
if __name__ == "__main__":
    app = create_app('development')  # Uses DevelopmentConfig
    app.run(debug=True)  # Auto-reload on code changes
```

**Debug mode gives you:**
- Interactive debugger in browser on errors
- Auto-reload when you save files
- Detailed error pages with stack traces

---

### Common Issues

**Issue: "Template not found"**
```
jinja2.exceptions.TemplateNotFound: index.html
```

**Fix:** Check template folder path in `create_app()`:
```python
app = Flask(__name__, template_folder="../templates")
```

---

**Issue: "No app context"**
```
RuntimeError: Working outside of application context
```

**Fix:** Use `with app.app_context():` or call function within a request

---

**Issue: "404 Not Found" for routes**

**Debug:**
```python
# List all registered routes
@app.route("/debug/routes")
def list_routes():
    import urllib
    output = []
    for rule in app.url_map.iter_rules():
        output.append(f"{rule.endpoint}: {rule.rule}")
    return "<br>".join(output)
```

---

### Useful Debug Prints

```python
@bp.route("/")
def index():
    # Print current URL
    print(f"URL: {request.url}")

    # Print query params
    print(f"Query params: {dict(request.args)}")

    # Print service status
    service = _property_service()
    print(f"Service cache: {service._cache.keys()}")

    # Print template variables
    data = {"properties": [...]}
    print(f"Passing to template: {data.keys()}")

    return render_template("index.html", **data)
```

---

### Testing Individual Components

```python
# Test service directly (without Flask)
from flask_app.services.properties import PropertyService

service = PropertyService(
    supabase_url="your_url",
    supabase_key="your_key"
)

# Test data fetching
properties = service.list_properties()
print(f"Fetched {len(properties)} properties")

# Test filtering
filtered = service.filter_properties(min_price=5000, max_price=10000)
print(f"Filtered to {len(filtered)} properties")

# Test individual property lookup
prop = service.get_property_by_slug("some-slug-123")
print(f"Found: {prop.title if prop else 'Not found'}")
```

---

## Quick Reference: This App's Structure

```
wsgi.py                        # Entry point - creates and runs app
│
flask_app/
├── __init__.py               # Application factory (create_app)
│   └── create_app()          # Sets up: config, services, blueprints, context
│
├── config.py                 # Configuration classes (Dev/Prod)
│   ├── DevelopmentConfig     # DEBUG=True
│   └── ProductionConfig      # DEBUG=False
│
├── constants.py              # App constants (STATUS_LABELS, map defaults)
│
├── views.py                  # Main blueprint - routes for user pages
│   ├── @bp.route("/")        # Homepage with all listings
│   └── @bp.route("/listing/<slug>")  # Detail page for one listing
│
├── errors.py                 # Error handlers blueprint
│   ├── @errors_bp.app_errorhandler(404)  # Custom 404 page
│   └── @errors_bp.app_errorhandler(500)  # Custom 500 page
│
├── services/
│   └── properties.py         # PropertyService - data access layer
│       ├── list_properties() # Fetch all properties (cached)
│       ├── get_property_by_slug()  # Get one property
│       └── filter_properties()     # Apply filters
│
└── utils/
    └── map_builder.py        # Map generation utilities
        └── build_map_html()  # Create Folium map, extract HTML

templates/
├── base.html                 # Base layout (header, footer)
├── index.html               # Homepage template
├── listing_detail.html      # Detail page template
└── errors/
    ├── 404.html             # Not found page
    └── 500.html             # Server error page

static/
└── css/
    └── main.css             # Styles
```

---

## Next Steps

Now that you understand Flask fundamentals:

1. **Experiment**: Change a route URL and see how `url_for()` adapts
2. **Add a Route**: Try adding a new page (e.g., `/about`)
3. **Modify a View**: Add a new filter parameter
4. **Create a Template**: Make a new page that displays specific data
5. **Add Error Handling**: Handle edge cases with `abort()` and custom error pages

**Remember:** Flask is just Python functions responding to HTTP requests. Each route is a function, each template is a string with placeholders, and each request is independent. No magic, no reruns—just functions!
