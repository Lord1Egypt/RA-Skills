#nullable enable
using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Interop;

namespace DesktopLayout;

internal readonly record struct SavedWindowBounds(double Left, double Top, double Width, double Height, bool Maximized);

// Clamp saved normal bounds into active monitor work areas (preserving negative secondary-monitor coordinates)
// and persist pre-maximize bounds across Maximized -> Minimized -> Close transitions.
internal static class WindowBounds
{
    private static Rect? SelectWorkArea(Rect bounds, IReadOnlyList<Rect> workAreas)
    {
        Rect? best = null;
        double bestIntersection = 0;
        double bestDistance = double.PositiveInfinity;
        double centerX = bounds.Left + (bounds.Width / 2.0);
        double centerY = bounds.Top + (bounds.Height / 2.0);

        foreach (var area in workAreas)
        {
            if (!IsValidRect(area)) continue;
            var overlap = Rect.Intersect(bounds, area);
            double overlapArea = !overlap.IsEmpty && overlap.Width > 0 && overlap.Height > 0
                ? overlap.Width * overlap.Height
                : 0;
            if (overlapArea > bestIntersection)
            {
                bestIntersection = overlapArea;
                best = area;
            }
            else if (bestIntersection == 0)
            {
                double dx = centerX - (area.Left + (area.Width / 2.0));
                double dy = centerY - (area.Top + (area.Height / 2.0));
                double distance = (dx * dx) + (dy * dy);
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    best = area;
                }
            }
        }

        return best;
    }

    public static Rect Clamp(Rect bounds, IReadOnlyList<Rect> workAreas, Size minSize = default)
    {
        ArgumentNullException.ThrowIfNull(workAreas);
        if (!IsValidRect(bounds))
            throw new ArgumentException("Bounds must have finite coordinates and positive size.", nameof(bounds));
        var work = SelectWorkArea(bounds, workAreas)
            ?? throw new ArgumentException("At least one positive finite work area is required.", nameof(workAreas));

        double minWidth = double.IsFinite(minSize.Width) && minSize.Width > 0
            ? Math.Min(minSize.Width, work.Width)
            : Math.Min(1.0, work.Width);
        double minHeight = double.IsFinite(minSize.Height) && minSize.Height > 0
            ? Math.Min(minSize.Height, work.Height)
            : Math.Min(1.0, work.Height);

        double width = Math.Clamp(bounds.Width, minWidth, work.Width);
        double height = Math.Clamp(bounds.Height, minHeight, work.Height);
        double left = Math.Clamp(bounds.Left, work.Left, work.Left + (work.Width - width));
        double top = Math.Clamp(bounds.Top, work.Top, work.Top + (work.Height - height));
        return new Rect(left, top, width, height);
    }

    public static void Track(Window window, SavedWindowBounds? initial, IReadOnlyList<Rect> workAreas, Action<SavedWindowBounds> save)
    {
        ArgumentNullException.ThrowIfNull(window);
        ArgumentNullException.ThrowIfNull(workAreas);
        ArgumentNullException.ThrowIfNull(save);

        Rect normal = Rect.Empty;
        bool maximized = false;
        bool restoringMaximized = false;

        if (initial is SavedWindowBounds saved && workAreas.Count > 0 &&
            IsValidBounds(saved.Left, saved.Top, saved.Width, saved.Height))
        {
            var designMin = new Size(window.MinWidth, window.MinHeight);
            var appliedMin = designMin;
            void ApplyMinimum(double availableWidth, double availableHeight)
            {
                // Respect a new minimum supplied by the host or a binding since the previous move.
                if (window.MinWidth != appliedMin.Width) designMin.Width = window.MinWidth;
                if (window.MinHeight != appliedMin.Height) designMin.Height = window.MinHeight;
                appliedMin = new Size(Math.Min(designMin.Width, availableWidth), Math.Min(designMin.Height, availableHeight));
                if (window.MinWidth != appliedMin.Width) window.SetCurrentValue(Window.MinWidthProperty, appliedMin.Width);
                if (window.MinHeight != appliedMin.Height) window.SetCurrentValue(Window.MinHeightProperty, appliedMin.Height);
            }
            normal = Clamp(new Rect(saved.Left, saved.Top, saved.Width, saved.Height), workAreas, designMin);
            ApplyMinimum(normal.Width, normal.Height);
            window.WindowStartupLocation = WindowStartupLocation.Manual;
            window.Left = normal.Left;
            window.Top = normal.Top;
            window.Width = normal.Width;
            window.Height = normal.Height;
            void RefreshMinimum()
            {
                if (window.WindowState != WindowState.Normal ||
                    !IsValidBounds(window.Left, window.Top, window.ActualWidth, window.ActualHeight)) return;
                var current = new Rect(window.Left, window.Top, window.ActualWidth, window.ActualHeight);
                if (SelectWorkArea(current, workAreas) is Rect area) ApplyMinimum(area.Width, area.Height);
            }
            window.LocationChanged += (_, _) => RefreshMinimum();
            window.DpiChanged += (_, _) => window.Dispatcher.InvokeAsync(RefreshMinimum);
            window.StateChanged += (_, _) => RefreshMinimum();
            maximized = saved.Maximized;
            if (saved.Maximized)
            {
                if (new WindowInteropHelper(window).Handle != IntPtr.Zero)
                    window.WindowState = WindowState.Maximized;
                else
                    restoringMaximized = true;
            }
        }

        void Capture()
        {
            if (restoringMaximized || window.WindowState == WindowState.Minimized) return;
            if (window.WindowState == WindowState.Maximized)
            {
                if (IsValidRect(window.RestoreBounds)) normal = window.RestoreBounds;
                maximized = true;
                return;
            }
            double width = window.ActualWidth > 0 ? window.ActualWidth : window.Width;
            double height = window.ActualHeight > 0 ? window.ActualHeight : window.Height;
            var current = new Rect(window.Left, window.Top, width, height);
            if (IsValidRect(current)) normal = current;
            maximized = false;
        }

        window.SourceInitialized += (_, _) =>
        {
            if (restoringMaximized)
            {
                restoringMaximized = false;
                window.WindowState = WindowState.Maximized;
            }
            Capture();
        };
        window.LocationChanged += (_, _) => Capture();
        window.SizeChanged += (_, _) => Capture();
        window.StateChanged += (_, _) => Capture();
        window.Closing += (_, _) =>
        {
            Capture();
            if (IsValidRect(normal))
                save(new SavedWindowBounds(normal.Left, normal.Top, normal.Width, normal.Height, maximized));
        };
    }

    private static bool IsValidRect(Rect rect)
        => IsValidBounds(rect.Left, rect.Top, rect.Width, rect.Height);

    private static bool IsValidBounds(double left, double top, double width, double height)
        => double.IsFinite(left) && double.IsFinite(top) &&
           double.IsFinite(width) && width > 0 && double.IsFinite(height) && height > 0;
}
