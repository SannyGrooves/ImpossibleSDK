using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices.WindowsRuntime;
using System.Threading.Tasks;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Controls.Primitives;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Media.Imaging;

namespace Reference;

public partial class App
{
    private static async Task<MenuFlyoutItemBase> MenuRow(CaseSpec row, double scale, bool dark)
    {
        var properties = row.Properties ?? new();
        string label = properties.TryGetValue("Text", out var text) ? text.GetString() ?? "" : "";
        bool check = properties.TryGetValue("IsChecked", out var bit) && bit.GetBoolean();
        IconElement? icon = properties.ContainsKey("Icon")
            ? new ImageIcon { Source = await LoadCaptionIcon("Calculator", scale, dark) } : null;
        MenuFlyoutItemBase item = row.Control switch
        {
            "MenuFlyoutItem" => new MenuFlyoutItem { Text = label, Icon = icon },
            "ToggleMenuFlyoutItem" => new ToggleMenuFlyoutItem { Text = label, IsChecked = check, Icon = icon },
            "RadioMenuFlyoutItem" => new RadioMenuFlyoutItem { Text = label, IsChecked = check, Icon = icon },
            "MenuFlyoutSubItem" => new MenuFlyoutSubItem { Text = label, Icon = icon,
                Items = { new MenuFlyoutItem { Text = "Child" } } },
            "SplitMenuFlyoutItem" => new SplitMenuFlyoutItem { Text = label, Icon = icon,
                Items = { new MenuFlyoutItem { Text = "Child" } } },
            "MenuFlyoutSeparator" => new MenuFlyoutSeparator(),
            _ => throw new InvalidOperationException(row.Control)
        };
        item.FontFamily = new FontFamily("Selawik");
        if (properties.TryGetValue("IsEnabled", out var enabled)) item.IsEnabled = enabled.GetBoolean();
        if (properties.TryGetValue("KeyboardAcceleratorTextOverride", out var hint) && item is MenuFlyoutItem command)
            command.KeyboardAcceleratorTextOverride = hint.GetString();
        return item;
    }

    private static async Task<object> CaptureMenu(Window window, Grid canvas, string folder, CaseSpec spec,
                                                  ElementTheme theme, FlowDirection flow)
    {
        canvas.Children.Clear();
        var anchor = new Button { Content = "Menu", RequestedTheme = theme, FlowDirection = flow };
        canvas.Children.Add(anchor);
        canvas.UpdateLayout();
        var menu = new MenuFlyout();
        foreach (var row in spec.Children ?? throw new InvalidOperationException("Menu rows required"))
            menu.Items.Add(await MenuRow(row, spec.Scale, anchor.ActualTheme == ElementTheme.Dark));
        if (menu.Items.Count == 0) throw new InvalidOperationException("Empty menu");
        var opened = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        var closed = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        menu.Opened += (_, _) => opened.TrySetResult(true);
        menu.Closed += (_, _) => closed.TrySetResult(true);
        anchor.Focus(FocusState.Keyboard);
        menu.ShowAt(anchor);
        try
        {
            await opened.Task.WaitAsync(TimeSpan.FromSeconds(5));
            DependencyObject? parent = menu.Items[0];
            while (parent != null && parent is not MenuFlyoutPresenter) parent = VisualTreeHelper.GetParent(parent);
            if (parent is not MenuFlyoutPresenter presenter) throw new InvalidOperationException("Missing open presenter");
            presenter.RequestedTheme = theme;
            presenter.FlowDirection = flow;
            presenter.MaxWidth = spec.Frame.Width;
            presenter.MaxHeight = spec.Frame.Height;
            presenter.UpdateLayout();
            await Task.Delay(100);
            bool awaited = false;
            if (!string.IsNullOrEmpty(spec.State))
                awaited = await ApplyVisualStateAsync(spec.Id, menu.Items[0], spec.State, false, spec.StoryboardTimeoutMs);
            presenter.UpdateLayout();
            var bitmap = new RenderTargetBitmap();
            int w = (int)Math.Round(presenter.ActualWidth * spec.Scale);
            int h = (int)Math.Round(presenter.ActualHeight * spec.Scale);
            byte[] pixels = [];
            for (int same = 0, tries = 0; same < 3; ++tries)
            {
                if (tries == 40) throw new InvalidOperationException(spec.Id + ": popup did not settle");
                await bitmap.RenderAsync(presenter, w, h);
                var next = (await bitmap.GetPixelsAsync()).ToArray();
                same = next.AsSpan().SequenceEqual(pixels) ? same + 1 : 0;
                pixels = next;
                await Task.Delay(40);
            }
            string file = spec.Id + ".bgra";
            File.WriteAllBytes(Path.Combine(folder, file), pixels);
            var layout = Dump.DumpLayout(presenter);
            var automation = Dump.DumpAutomation(presenter, presenter);
            var script = spec.Script is { Count: > 0 } ? await Script.RunAsync(window, presenter, spec.Script) : null;
            return new { id = spec.Id, control = spec.CaseGroup, xaml_control = spec.Control,
                theme = spec.Theme, scale = spec.Scale, flow_direction = spec.FlowDirection,
                logical_width = presenter.ActualWidth, logical_height = presenter.ActualHeight,
                width = bitmap.PixelWidth, height = bitmap.PixelHeight, file, state = spec.State,
                storyboard_awaited = awaited, layout, automation, script_log = script };
        }
        finally
        {
            menu.Hide();
            await closed.Task.WaitAsync(TimeSpan.FromSeconds(5));
            canvas.Children.Clear();
        }
    }
}
