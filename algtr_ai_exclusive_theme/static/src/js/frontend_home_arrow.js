/** @odoo-module **/

/**
 * Website front-end: on the live site, Odoo shows editors a "front-end to
 * back-end" bar with an apps grid that opens a dropdown of apps. Turn that
 * grid into a single "Go to Home" arrow that returns to the backend, matching
 * the rest of the theme's navigation.
 *
 * Done client-side so the base theme does not need to depend on ``website``:
 * without the Website app the button is simply absent and this is a no-op.
 * Served in ``web.assets_frontend_minimal`` (like website's redirect.js) so it
 * runs as soon as the DOM is parsed, before the bar is revealed and before the
 * lazy bundle (Bootstrap dropdowns) loads. The native, already translated
 * "Go to your Odoo Apps" title is kept: the arrow leads to the apps home.
 */
function toHomeArrow() {
    const appsBtnEl = document.querySelector(".o_frontend_to_backend_apps_btn");
    if (!appsBtnEl) {
        return;
    }
    appsBtnEl.setAttribute("href", "/odoo");
    appsBtnEl.removeAttribute("data-bs-toggle");
    appsBtnEl.removeAttribute("data-bs-display");
    appsBtnEl.querySelector("i[data-icon]")?.setAttribute("data-icon", "arrow_back");
    // Drop the now-unused apps dropdown
    document.querySelector(".o_frontend_to_backend_apps_menu")?.remove();
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", toHomeArrow);
} else {
    toHomeArrow();
}
