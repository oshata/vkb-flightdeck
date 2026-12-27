Name:           vkb-flightdeck
Version:        0.3.10
Release:        1%{?dist}
Summary:        Visual HOTAS/HOSAS configurator and Linux/Proton bridge for VKB-Sim controllers
License:        MIT
URL:            https://github.com/oshata/vkb-flightdeck
BuildArch:      noarch
Requires:       python3 >= 3.10
Requires:       python3-evdev
Recommends:     python3-gobject
Recommends:     libayatana-appindicator-gtk3
Recommends:     libnotify

%description
VKB FlightDeck is an open-source Linux/Proton HOTAS/HOSAS visual configurator,
evdev-to-uinput/uhid virtual controller bridge, cross-desktop system tray, and
reverse-engineered VKBDevCfg / NJoy32 USB HID protocol bench.

%install
mkdir -p %{buildroot}%{_datadir}/vkb-flightdeck %{buildroot}%{_bindir} %{buildroot}%{_datadir}/applications
cp -a vkb-ac8-configurator.py vkb-ac8-hotas.py vkb-tray.py vkb-ac8-launch.sh vkb-diagram-boxes.json vkb-*.png ui port assets %{buildroot}%{_datadir}/vkb-flightdeck/
cat > %{buildroot}%{_bindir}/vkb-flightdeck <<'EOF'
#!/usr/bin/env bash
exec python3 /usr/share/vkb-flightdeck/vkb-ac8-configurator.py "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/vkb-flightdeck

%files
%{_bindir}/vkb-flightdeck
%{_datadir}/vkb-flightdeck
