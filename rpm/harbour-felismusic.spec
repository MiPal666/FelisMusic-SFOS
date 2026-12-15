Name:       harbour-felismusic
Summary:    Native YouTube Music player for Sailfish OS
Version:    1.0.5
Release:    1
Group:      Qt/Qt
License:    GPL-3.0-or-later
URL:        https://github.com/MiPal666/FelisMusic-SFOS
Source0:    %{name}-%{version}.tar.bz2
Requires:   amber-qml-plugin-mpris
Requires:   sailfishsilica-qt5
Requires:   sailfish-components-webview-qt5
Requires:   sailfish-components-webview-qt5-pickers
Requires:   pyotherside-qml-plugin-python3-qt5
Requires:   qt5-qtdeclarative-import-multimedia
Requires:   python3-base >= 3.11
Requires:   python3-libs >= 3.11
Requires:   sailfishsecretsdaemon
BuildRequires: pkgconfig(sailfishapp) >= 1.0.2
BuildRequires: pkgconfig(sailfishsecrets)
BuildRequires: pkgconfig(Qt5Core)
BuildRequires: pkgconfig(Qt5Qml)
BuildRequires: pkgconfig(Qt5Quick)
BuildRequires: python3-base
BuildRequires: pkgconfig(python3-embed)
BuildRequires: desktop-file-utils
BuildRequires: qt5-qttools-linguist

# These Python modules are private to the app, with dependencies bundled in
# vendor/python. Static import scanning also mistakes optional pyOpenSSL and
# stdlib sqlite3 for mandatory Python distributions. Keep ELF scanning active
# for the launcher and vendor/bin/deno; declare system Python explicitly above.
%global __requires_exclude_from ^%{_datadir}/%{name}/(python|vendor/python)/.*$
%global __provides_exclude_from ^%{_datadir}/%{name}/(python|vendor/python)/.*$

%description
YouTube Music player with native Silica search, Google WebView sign-in, direct
audio with yt-dlp fallback, playback controls, seeking and cover actions.
Python libraries and ARM64 Deno are bundled; no development venv is required.

%prep
%setup -q -n %{name}-%{version}

%build
python3 tools/prepare_vendor.py --check || { echo "Run bash tools/build-rpm.sh or python3 -B tools/prepare_vendor.py --update on the build host first"; exit 1; }
%qmake5 FELISMUSIC_VERSION=%{version}-%{release}
sed -i -E 's/(^|[[:space:]])-fstack-protector([[:space:]]|$)/\1-fstack-protector-strong\2/g' Makefile
grep -E '^CXXFLAGS[[:space:]]*=.*-fstack-protector-strong([[:space:]]|$)' Makefile
! grep -E '^CXXFLAGS[[:space:]]*=.*[[:space:]]-fstack-protector([[:space:]]|$)' Makefile
grep -E '^LFLAGS[[:space:]]*=.*-Wl,-z,relro,-z,now([[:space:]]|$)' Makefile
%make_build

%install
%qmake5_install
python3 tools/install_vendor.py vendor/runtime.zip %{buildroot}%{_datadir}/%{name}/vendor
install -d -m 0755 %{buildroot}%{_datadir}/%{name}/translations
lrelease -nounfinished translations/%{name}-cs.ts -qm %{buildroot}%{_datadir}/%{name}/translations/%{name}-cs.qm
desktop-file-install --delete-original --dir %{buildroot}%{_datadir}/applications %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE COPYRIGHT
%doc README.md README.cs.md CHANGELOG.md THIRD_PARTY.md
%{_bindir}/%{name}
%{_datadir}/%{name}
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/*/apps/%{name}.png
