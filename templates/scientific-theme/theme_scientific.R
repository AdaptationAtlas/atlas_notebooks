# theme_scientific.R
# Scientific & Policy Web Tool Theme for Shiny / bslib
# Derived from CGIAR cattle-ghg-uncertainty design architecture
# (https://github.com/CGIAR-Climate-Data-Hub/cattle-ghg-uncertainty)

#' Return a bslib theme configured with the scientific design system
#'
#' @param font_base Character font name for UI copy (default "DM Sans")
#' @param font_code Character font name for monospace numbers/code (default "JetBrains Mono")
#' @return A bslib::bs_theme object
#' @export
theme_scientific <- function(font_base = "DM Sans", font_code = "JetBrains Mono") {
  bslib::bs_theme(
    version = 5,
    primary = "#2D6A4F",      # Deep forest green
    secondary = "#40916C",    # Moss green
    success = "#2D6A4F",      # Success brand green
    danger = "#C1121F",       # Deep crimson
    warning = "#E09F3E",      # Warm amber
    bg = "#F7F5F0",           # Warm stationery parchment
    fg = "#1A1A1A",           # Charcoal
    base_font = bslib::font_google(font_base),
    code_font = bslib::font_google(font_code),
    "border-color" = "#E0DDD5",
    "card-border-radius" = "12px",
    "card-bg" = "#FFFFFF",
    "card-border-color" = "#E0DDD5",
    "card-box-shadow" = "0 2px 8px rgba(0, 0, 0, 0.04)",
    "btn-border-radius" = "8px",
    "navbar-light-bg" = "linear-gradient(135deg, #1B4332 0%, #2D6A4F 100%)",
    "navbar-light-color" = "rgba(255, 255, 255, 0.85)",
    "navbar-light-active-color" = "#FFFFFF"
  )
}

#' Inject Javascript for Compacting Sticky Header with Hysteresis
#'
#' Place this inside tags$head() in your UI definition.
#'
#' @return HTML tags containing script tag
#' @export
scientific_header_js <- function() {
  htmltools::tags$script(htmltools::HTML("
    // Compact sticky header past 160px scroll, restore below 40px
    var _navCompact = false;
    window.addEventListener('scroll', function() {
      var nb = document.querySelector('.navbar');
      if (!nb) return;
      var y = window.scrollY;
      if (!_navCompact && y > 160) {
        _navCompact = true;
        nb.classList.add('navbar-compact');
      } else if (_navCompact && y < 40) {
        _navCompact = false;
        nb.classList.remove('navbar-compact');
      }
    }, { passive: true });
  "))
}
