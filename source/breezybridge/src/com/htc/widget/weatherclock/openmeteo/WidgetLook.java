package com.htc.widget.weatherclock.openmeteo;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Resources;
import android.os.Build;
import android.util.TypedValue;
import android.widget.RemoteViews;

/**
 * The widget's look settings: the size of the weather icon and of the 5-day forecast's icons, the size of the
 * weather animation and whether the widget's icon hides while it plays. Sizes are set from code
 * (RemoteViews.setViewLayout*, Android 12+); on older Android the layout's own sizes stay.
 */
final class WidgetLook {
    static final int[] ICON_SIZES = {80, 100, 120, 140};
    static final int[] FORECAST_DELTA_DP = {-8, 0, 8};

    private WidgetLook() {
    }

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getSharedPreferences("breezy", 0);
    }

    /** The weather icon's size in percent of HTC's. */
    static int iconSize(Context ctx) {
        return prefs(ctx).getInt("icon_size", 100);
    }

    static void setIconSize(Context ctx, int pct) {
        prefs(ctx).edit().putInt("icon_size", pct).apply();
    }

    /** 0 small, 1 medium (the layout's), 2 large. */
    static int forecastIcons(Context ctx) {
        return prefs(ctx).getInt("forecast_icons", 1);
    }

    static void setForecastIcons(Context ctx, int i) {
        prefs(ctx).edit().putInt("forecast_icons", i).apply();
    }

    /** The tap and unlock animations fill the screen instead of growing out of the widget's icon. */
    static boolean animFullScreen(Context ctx) {
        return prefs(ctx).getBoolean("anim_full_screen", false);
    }

    static void setAnimFullScreen(Context ctx, boolean on) {
        prefs(ctx).edit().putBoolean("anim_full_screen", on).apply();
    }

    /** The widget's own icon hides while the animation plays over it. */
    static boolean hideIcon(Context ctx) {
        return prefs(ctx).getBoolean("hide_icon_anim", true);
    }

    static void setHideIcon(Context ctx, boolean on) {
        prefs(ctx).edit().putBoolean("hide_icon_anim", on).apply();
    }

    /**
     * The icon block (sun_block) resized about its centre: larger by 2d, with margins of -d on each side, so
     * nothing around it moves. Its parent doesn't clip it (build_weather_change.py, build_classic.py).
     */
    static void apply(Context ctx, RemoteViews rv) {
        background(ctx, rv);
        if (Build.VERSION.SDK_INT < 31) return;
        try {
            Resources res = ctx.getResources();
            String pkg = ctx.getPackageName();
            int id = res.getIdentifier("sun_block", "id", pkg);
            int wId = res.getIdentifier("weatherclock_sun_width", "dimen", pkg);
            int hId = res.getIdentifier("weatherclock_sun_height", "dimen", pkg);
            // AM/PM stands left of the 1 of 10-12, where the 0 of a two-digit hour is. Classic: moved below the 0;
            // Modern, whose digit row clips it there: into the 0.
            int ampm = res.getIdentifier("digital_am_pm", "id", pkg);
            if (ampm != 0) {
                boolean zero = FlipStyle.leadingZero(ctx), classic = FlipStyle.classic(ctx);
                float dp = res.getDisplayMetrics().density;
                // A margin, not a translation: the frame around it, which clips it, is as wide as it needs.
                rv.setViewLayoutMargin(ampm, RemoteViews.MARGIN_LEFT, zero && !classic ? 21 * dp : 0,
                        TypedValue.COMPLEX_UNIT_PX);
                rv.setFloat(ampm, "setTranslationY", !zero ? 0 : classic ? 20 * dp : -18 * dp);
            }
            if (id == 0 || wId == 0 || hId == 0) return;
            float f = iconSize(ctx) / 100f, w = res.getDimension(wId), h = res.getDimension(hId);
            float dx = w * (f - 1) / 2, dy = h * (f - 1) / 2;
            int px = TypedValue.COMPLEX_UNIT_PX;
            rv.setViewLayoutWidth(id, w * f, px);
            rv.setViewLayoutHeight(id, h * f, px);
            rv.setViewLayoutMargin(id, RemoteViews.MARGIN_LEFT, -dx, px);
            rv.setViewLayoutMargin(id, RemoteViews.MARGIN_RIGHT, -dx, px);
            rv.setViewLayoutMargin(id, RemoteViews.MARGIN_TOP, -dy, px);
            rv.setViewLayoutMargin(id, RemoteViews.MARGIN_BOTTOM, -dy, px);
        } catch (Throwable t) {
            android.util.Log.w(BreezyWeather.TAG, "icon size", t);
        }
    }

    /** The opacities of the setting "Widget background", in percent. */
    static final int[] BACKGROUNDS = {100, 60, 30, 0};

    static int background(Context ctx) {
        return prefs(ctx).getInt("background", 100);
    }

    static void setBackground(Context ctx, int pct) {
        prefs(ctx).edit().putInt("background", pct).apply();
    }

    /** Fades the panel behind the weather and the forecast's; the clock's cards and the weather stay. */
    private static void background(Context ctx, RemoteViews rv) {
        try {
            Resources res = ctx.getResources();
            String pkg = ctx.getPackageName();
            int alpha = Math.round(background(ctx) * 2.55f);
            int panel = res.getIdentifier("search_go_btn", "id", pkg);
            if (panel != 0) rv.setInt(panel, "setImageAlpha", alpha);
            if (FlipStyle.classic(ctx)) {
                int glass = res.getIdentifier("search_mag_icon", "id", pkg);
                if (glass != 0) rv.setInt(glass, "setImageAlpha", alpha);
                return;
            }
            int row = res.getIdentifier("forecast_row", "id", pkg);
            if (row == 0) return;
            if (Build.VERSION.SDK_INT >= 31) {
                rv.setBlendMode(row, "setBackgroundTintBlendMode", android.graphics.BlendMode.MODULATE);
                rv.setColorStateList(row, "setBackgroundTintList",
                        android.content.res.ColorStateList.valueOf(alpha << 24 | 0xffffff));
            } else {
                rv.setInt(row, "setBackgroundResource",
                        alpha < 128 ? 0 : res.getIdentifier("common_panel_dark", "drawable", pkg));
            }
        } catch (Throwable t) {
            android.util.Log.w(BreezyWeather.TAG, "widget background", t);
        }
    }

    // ---- Fitting the clock and the forecast into the widget ----

    /** The setting "Shrink the widget…": off by default, as the smaller clock looks worse where the row did fit. */
    static boolean fitForecast(Context ctx) {
        return prefs(ctx).getBoolean("fit_forecast", false);
    }

    static void setFitForecast(Context ctx, boolean on) {
        prefs(ctx).edit().putBoolean("fit_forecast", on).apply();
    }

    /** Widget id -> the scale last sent, so a resize that arrives with a partial update is noticed. */
    private static final java.util.Map<Integer, Float> sFitted = new java.util.concurrent.ConcurrentHashMap<>();
    /** Not even this much room under the clock: a 4x2 widget, where the row stays cut off. */
    private static final float MIN_ROW_DP = 0;
    private static final float MIN_SCALE = 0.7f;

    /**
     * With the forecast on, a widget three rows high may still be too low for the clock (240dp) and the row (80dp):
     * the rows of a 5x6 grid (Pixel 10a) are lower than those of a 4x5 one. The whole widget is then laid out at
     * the height it needs and scaled down to the height it has. Called for every update sent (WidgetLog); returns
     * the views to send, a copy when the size goes in, as the caller sends the same views to its other widgets.
     */
    static RemoteViews fit(android.appwidget.AppWidgetManager mgr, int id, RemoteViews rv, boolean full) {
        if (Build.VERSION.SDK_INT < 31 || rv == null) return rv;
        try {
            Context ctx = WidgetLog.app();
            android.appwidget.AppWidgetProviderInfo info = ctx == null ? null : mgr.getAppWidgetInfo(id);
            if (info == null || !FlipAnimV3.PROVIDER_4X2.equals(info.provider.getClassName())) return rv;
            boolean land = ctx.getResources().getConfiguration().orientation
                    == android.content.res.Configuration.ORIENTATION_LANDSCAPE;
            int have = mgr.getAppWidgetOptions(id).getInt(land
                    ? android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT
                    : android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT);
            float scale = scale(ctx, have);
            Float was = sFitted.get(id);
            // Always with a full update: the launcher may reuse the views, still scaled, from the one before.
            if (full || was == null || was != scale) {
                rv = new RemoteViews(rv);
                scaleTo(ctx, rv, have, scale);
                sFitted.put(id, scale);
            }
        } catch (Throwable t) {
            android.util.Log.w(BreezyWeather.TAG, "fit", t);
        }
        return rv;
    }

    /** 1 unless the forecast and the setting are on and it doesn't quite fit into {@code have} dp (0: the launcher didn't say). */
    static float scale(Context ctx, int have) {
        if (have <= 0 || !WidgetForecast.enabled(ctx) || !fitForecast(ctx)) return 1;
        Resources res = ctx.getResources();
        String pkg = ctx.getPackageName();
        android.util.DisplayMetrics dm = res.getDisplayMetrics();
        float clock = (res.getDimension(res.getIdentifier("weatherclock_base_margin_top", "dimen", pkg))
                + res.getDimension(res.getIdentifier("weatherclock_base_height", "dimen", pkg))) / dm.density + 2;
        if (have < clock + MIN_ROW_DP) return 1;
        float sp = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, 1.2f, dm) / dm.density;  // a line per sp
        int delta = FORECAST_DELTA_DP[Math.max(0, Math.min(2, forecastIcons(ctx)))];
        float row = FlipStyle.classic(ctx) ? 46 + delta + (13 + 11) * sp + 6 : Math.max(80, 40 + delta + 24 * sp + 6);
        return Math.max(MIN_SCALE, Math.min(1, have / (clock + row)));
    }

    /** The host centres its child, so a root higher than the widget, scaled about its centre, fills it again. */
    static void scaleTo(Context ctx, RemoteViews rv, int have, float scale) {
        int root = ctx.getResources().getIdentifier("widget_layout", "id", ctx.getPackageName());
        if (root == 0) return;
        if (scale < 1) {
            rv.setViewLayoutHeight(root, have / scale, TypedValue.COMPLEX_UNIT_DIP);
        } else {
            rv.setViewLayoutHeight(root, android.view.ViewGroup.LayoutParams.MATCH_PARENT, TypedValue.COMPLEX_UNIT_PX);
        }
        rv.setFloat(root, "setScaleX", scale);
        rv.setFloat(root, "setScaleY", scale);
    }

    /** A forecast icon at the chosen size (base: the layout's, 40dp Modern, 46dp Classic). */
    static void forecastIcon(Context ctx, RemoteViews rv, int iconId) {
        if (Build.VERSION.SDK_INT < 31 || iconId == 0) return;
        float dp = (FlipStyle.classic(ctx) ? 46 : 40) + FORECAST_DELTA_DP[Math.max(0, Math.min(2, forecastIcons(ctx)))];
        rv.setViewLayoutWidth(iconId, dp, TypedValue.COMPLEX_UNIT_DIP);
        rv.setViewLayoutHeight(iconId, dp, TypedValue.COMPLEX_UNIT_DIP);
    }
}
