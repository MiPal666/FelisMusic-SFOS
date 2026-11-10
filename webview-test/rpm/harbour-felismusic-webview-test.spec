Name:       harbour-felismusic-webview-test
Summary:    Sandboxed YouTube Music browser sign-in test
Version:    0.1.0
Release:    1
Group:      Qt/Qt
License:    GPL-3.0-or-later
Source0:    %{name}-%{version}.tar.bz2
Requires:   sailfishsilica-qt5
Requires:   sailfish-components-webview-qt5
Requires:   sailfish-components-webview-qt5-pickers
BuildRequires: pkgconfig(sailfishapp) >= 1.0.2
BuildRequires: pkgconfig(Qt5Core)
BuildRequires: pkgconfig(Qt5Qml)
BuildRequires: pkgconfig(Qt5Quick)
BuildRequires: sailfish-components-webview-qt5
BuildRequires: desktop-file-utils

%description
Temporary native WebView test for Google account sign-in inside Sailjail.
Shares the future FelisMusic application identity and owns its Gecko profile.
Does not read the system browser profile or require the Python development runtime.
Not a native music player. Remove before installing the full FelisMusic app.

%prep
%setup -q -n %{name}-%{version}

%build
%qmake5
%make_build

%install
%qmake5_install
desktop-file-install --delete-original --dir %{buildroot}%{_datadir}/applications %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE
%{_bindir}/%{name}
%{_datadir}/%{name}
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/*/apps/%{name}.png
