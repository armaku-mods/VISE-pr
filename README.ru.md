<div align="center">

<img alt="VISE — VI Script Extender" src="docs/assets/banner.jpg" width="100%">

<br/>

[![Latest Release](https://img.shields.io/github/v/release/letilav0/VISE?style=flat-square&label=Download&color=ec4899)](https://github.com/letilav0/VISE/releases/latest)
[![Fluxer Community](https://img.shields.io/badge/Fluxer-Join%20Community-5865F2?style=flat-square)](https://fluxer.gg/qVj9nZUv)
[![Windows + Linux CI](https://img.shields.io/github/actions/workflow/status/letilav0/VISE/offline-smoke.yml?branch=main&style=flat-square&label=CI&logo=githubactions&logoColor=white)](https://github.com/letilav0/VISE/actions/workflows/offline-smoke.yml)
[![Natives](https://img.shields.io/badge/1.0.2.1%20Natives-6%2C829%2F6%2C829%20Verified-f59e0b?style=flat-square)](https://letilav0.github.io/VISE/)
[![C ABI](https://img.shields.io/badge/C%2FC%2B%2B%20SDK-ABI%201.7-06b6d4?style=flat-square)](docs/abi.md)
[![Platforms](https://img.shields.io/badge/Windows%20%7C%20Linux-45%2B%20Runners%20%C2%B7%208%20Launchers-6366f1?style=flat-square)](#установка-30-секунд)
[![License](https://img.shields.io/github/license/letilav0/VISE?style=flat-square&color=10b981)](LICENSE)

<br/>

[English](README.md) | **Русский** | [Türkçe](README.tr.md)

<br/>

[Установка](#установка-30-секунд) &nbsp;&middot;&nbsp;
[Превью меню](#превью-меню-vise) &nbsp;&middot;&nbsp;
[Управление](#управление) &nbsp;&middot;&nbsp;
[Установка модов](#установка-модов) &nbsp;&middot;&nbsp;
[Создание модов](#написание-мода) &nbsp;&middot;&nbsp;
[Сообщество Fluxer](https://fluxer.gg/qVj9nZUv) &nbsp;&middot;&nbsp;
[Портал базы нативов](https://letilav0.github.io/VISE/) &nbsp;&middot;&nbsp;
[История изменений](CHANGELOG.md) &nbsp;&middot;&nbsp;
[Технические детали](#технический-обзор)

</div>

---

**VISE** (*VI Script Extender*) — открытый загрузчик модов, скриптовый фреймворк (**Luau с горячей перезагрузкой** + **C++ `.asi`/`.so`** + **совместимость с модами ViceHook `0.10.1` и ScriptHook-VI**) и встроенное трейнер-меню (`vise-menu.asi`) для офлайн-одиночной GTA VI (`1.0.2.1`).

Работает сразу на **VODKA**, **LarpCity**, **CNF-Larp**, **DILIH**, **Jaxe**, **Sousa**, **LARPSLOP**, **ReVIctory**, **Vesper**, **VIctory** и **Linux (`PengVIn` / `xmem`)** — включая сборки **VODKA Launcher** и **AmericasLauncher**. Без патча exe игры и без лишних зависимостей: просто перетащить файлы. Релизы модов, разбор проблем и обсуждение скриптов — в официальном [**сообществе VISE в Fluxer**](https://fluxer.gg/qVj9nZUv).

---

## Установка (30 секунд)

### Windows

Установщики узнают Aura, VODKA и VODKA RDNA, LarpCity, CNF-Larp, Larp-AMD, DILIH, Jaxe, Sousa, MiniXS, LARPSLOP, GIMZZY, ReVIctory, Vesper, VIctory, Foxhound, Darner, OceanDrive и более новые форки вроде DarlingLucia, JustCity, Clancy, Kestrel-Next и Project ReVIve.

- **Стоит VODKA `0.7.0+` или Ignition `1.3.11`?** В VODKA есть встроенная вкладка **Mods → VISE**, а вкладка **Mods** в Ignition ставит и обновляет VISE в один клик.
- **Вручную / установщик в один клик:**
  1. Откройте [**Releases**](https://github.com/letilav0/VISE/releases/latest) и скачайте **`VISE-Runner-Bundle-*-windows-x64.zip`** *(внутри VISE Core + встроенное **меню VISE** + **мышь и клавиатура ПК (`vise-mnk.asi`)** + **рантайм-VFS (`vise-vfs.asi`)** + **загрузчик скриптов Luau** + **совместимость с ViceHook/ScriptHook-VI** + **`Install-VISE.cmd`**)*.
  2. **Распакуйте весь ZIP и дважды щёлкните `Install-VISE.cmd`.** Скрипт сохранит уже лежащий `xinput1_4.dll` в бэкап и не затрёт `vise.ini`, настройки плагинов и ваши моды. Можно вызвать `Install-VISE.cmd /install "<dir>"` и `/uninstall "<dir>"` или просто скопировать файлы рядом с exe раннера.

Автопоиск покрывает VODKA Launcher, AmericasLauncher, Ignition, XSEmu, VILauncher, ViceLauncher, MiniXS Launcher и LARP Launcher. Переименованный раннер тоже находится, если в помеченной папке `bin\` или в каталоге сборки AmericasLauncher лежит один подходящий exe. Если в папке только сырые данные GTA VI, укажите папку, где лежит сам раннер.

| Раннер | Куда класть файлы |
| :--- | :--- |
| **VODKA / VODKA Launcher** | Папка с `vodka.exe` *(её сам находит `Install-VISE.cmd`)* |
| **Aura** | В v1.1.0 это `AURA\engine\`, рядом с `aura.exe` |
| **LarpCity / CNF-Larp / Larp** | `Larp\bin\` *(та же папка, что и `larp.exe`)* |
| **DILIH / Jaxe / Sousa / MiniXS** | Папка с exe раннера, например `bin\` внутри пакета |
| **AmericasLauncher** | В `%LOCALAPPDATA%\AmericasLauncher\sources\<runner>\` или в настроенном каталоге своих раннеров, рядом с установленным или собранным раннером |
| **LARPSLOP** | `LARPSLOP\` *(та же папка, что и `larp.exe`)* |
| **ReVIctory / VIctory** | Папка с `revictory.exe` или `victory.exe` |
| **Vesper** | `vesper\` *(та же папка, что и `vesper.exe`)* |
| **Linux (`PengVIn` / `xmem` / Linux Vesper)** | Запустите `./Install-VISE.sh` *(Proton-`run.sh` у PengVIn или нативный `LD_PRELOAD` — см. ниже)* |

   Рядом с `.exe` раннера должны появиться `xinput1_4.dll`, `vise_core.dll`, `vise.ini`, `profiles/`, `plugins/` и `scripts/`.
3. **Запустите игру как обычно.** Если трейнер ставили, дождитесь конца компиляции шейдеров и нажмите **`Insert`** *(по умолчанию на чистой установке; при обновлении поверх старой версии остаётся **`F4`**)*, чтобы открыть меню VISE.

В [VODKA 0.7.0](https://github.com/skuza-oss/vodka/blob/v0.7.0/README.md#mods) после установки откройте **Mods → VISE**: там загрузчик VISE, плагины и скрипты Luau. Переключатель **Native mods** в лаунчере управляет отдельным загрузчиком `mods/`.

В `Install-VISE.cmd` есть интерактивный выбор трейнера стрелками вверх/вниз (**VISE Menu**, **Kerosene + VISE Menu**, **только Kerosene** — офлайн из закреплённого `optional/kerosene.zip` внутри архива релиза, без скачивания с GitHub при установке, — или **None**; без вопросов — флаг `--no-trainer`). Скрипт пишет `ViceHook.ini` (`reload_key=145`, Scroll Lock), чтобы Kerosene (`F4`) и меню VISE (`Insert`) не мешали друг другу. Свежий `vise.ini` включает `enable_overlay = true` (оверлей ViceHook и Kerosene рисуется только с этим значением), `game_tick = frame` и `max_scripts = 32` в секции `[luau]`.

**Конфликты загрузчиков.** `xinput1_4.dll` от VISE должен лежать рядом с exe раннера. Чужой `xinput1_4.dll` его подменит. Обычные моды `.asi` кладите в `plugins/` раннера, скрипты `.luau` — в `scripts/`.

**Файлы релиза.** Для Windows и для Wine/Proton берите `VISE-Runner-Bundle-<version>-windows-x64.zip`. Для нативных раннеров Linux — `VISE-Linux-Runner-Bundle-<version>-linux-x64.tar.gz`. Архив `VISE-Offline-Luau-<version>-windows-x64.zip` — это SDK и офлайн-хосты для разработки и проверки модов.

> **Проверка, что всё встало:** после первого запуска рядом с `.exe` раннера появляется `vise.log`. В нём должна быть строка `matched target image: build='1.0.2.1'` и, если трейнер установлен, `loaded plugin 'vise-menu.asi'`.

### Linux (`PengVIn` / `xmem` / Linux Vesper)

1. Распакуйте **`VISE-Runner-Bundle-*-windows-x64.zip`** *(для Proton/Wine-`run.sh` у **PengVIn**, с полным оверлеем DX12)* или **`VISE-Linux-Runner-Bundle-*-linux-x64.tar.gz`** *(для нативных ELF `pengvin` / `xmem`)* со страницы [**Releases**](https://github.com/letilav0/VISE/releases/latest) и запустите установщик:
   ```bash
   ./Install-VISE.sh --install /path/to/runner   # или просто ./Install-VISE.sh — сам найдёт PengVIn / xmem
   ```
2. Запустите раннер:
   ```bash
   # PengVIn (Proton / Wine run.sh):
   cd ~/Games/PengVIn && ./run.sh play 'WINEDLLOVERRIDES=mmdevapi=b;d3dcompiler_47=n,b;xinput1_4=n,b;winemenubuilder.exe=d'

   # Нативный ELF Linux (нативный PengVIn / xmem):
   cd /path/to/native-runner && LD_PRELOAD="$PWD/libvise_core.so" ./xmem
   ```
   Настройка PengVIn, параметры запуска SteamOS и типичные проблемы — в [docs/linux-runner-guide.md](docs/linux-runner-guide.md).

---

## Управление

| Действие | Клавиатура | Геймпад (Xbox / PlayStation DualSense) |
| :--- | :--- | :--- |
| **Открыть / закрыть меню VISE** | `Insert` *(чистая установка)* или `F4` *(обновление)* | `LB / L1 + крестовина вправо` или `RB + крестовина влево` *(можно переназначить)* |
| **Общий хаб модов (UI Kit)** | `F10` | `LB + RB` / `L1 + R1` |
| **Внутриигровая нативная консоль** | `~` *(включите `vise-console.asi`)* | — |
| **Навигация** | `Стрелки` или `Numpad 8 / 2 / 4 / 6` | `Крестовина` / `левый стик` |
| **Выбор / переключение** | `Enter` или `Numpad 5` | `A` / `крест` |
| **Назад** | `Backspace` или `Numpad 0` | `B` / `круг` |
| **Быстрая прокрутка / прыжок** | `PageUp` / `PageDown` / `Home` / `End` | — |
| **Избранное / второе действие** | `F7` или `Numpad *` | `X` / `квадрат` |
| **Быстрые хоткеи** | *По умолчанию выключены* — включаются в **Settings -> Quick Hotkeys** (`Noclip`, `Freecam`, `First-Person`, `Waypoint TP`, `Heal + Repair`; чужие хуки не задевает) | — |
| **Блокировка обзора мышью (`vise-mnk.asi`)** | `F2` *(включено по умолчанию; `LMB` выстрел/газ, `RMB` прицел/тормоз, `X` чинит QTE на кнопку Xbox `X`; сам уходит в ожидание на раннерах с родной мышью и клавиатурой и при аппаратном геймпаде)* | Сам уступает геймпаду |

Полные бинды, чувствительность ADS и разбор `plugins/vise-mnk.ini`: **[Мышь и клавиатура на ПК](docs/mnk-controls.md)**.

---

## Установка модов

- **Моды на C++ / C (`.asi` в Windows, `.so` в Linux):** кладите в **`plugins/`** рядом с `.exe` раннера. Туда же идут обычные ASI, собранные без SDK VISE: VISE их держит загруженными, но сам не вызывает.
- **Скрипты Luau (`.luau`):** кладите в **`scripts/`** — правки **горячо перезагружаются прямо в игре**, без перезапуска.
- **Подмена отдельных ассетов и данных (`mods/` и `mods/stream/` через `plugins/vise-vfs.asi`):**
  - **Подмена точек монтирования (`mods/<mount>/<path>`):** положите отдельные `.meta`, `.xml`, `.ymt` или `.rpf` в `mods/<mount>/<path>` (например, `mods/common/data/handling.meta` подменяет `common:/data/handling.meta`, `mods/platform/...` подменяет `platform:/...`, `mods/g/...` подменяет `g:/...`).
  - **Пофайловый стриминг и аддоны (`mods/stream/`):** кладите отдельные стриминговые файлы RAGE9 (`.zft`, `.zdr`, `.ztd`, `.zcd`, `.zdd`, `.zbn`, `.zmap`, `.ztyp`, `.zmt` и т.д. — вложенные папки можно) прямо в `mods/stream/`, чтобы подменить стоковые стриминговые ассеты или зарегистрировать новые аддоны **без копирования `.rpf`**. Подробности в **[гайде по VFS и стримингу](docs/vfs-modding-guide.md)**.
- Выключить мод, не удаляя его? Перенесите в `plugins/disabled/` или `scripts/disabled/` (или переключайте скрипты и перенаправление VFS прямо в меню VISE).

---

## Превью меню VISE

Встроенный трейнер (`plugins/vise-menu.asi`, статические импорты строго только из `KERNEL32.dll`), написанный на публичном SDK VISE. Внутри: **402 транспорта** в 25 классах (**329** базовых моделей + **73** варианта полиции, служб и армии, спавн по имени/`0xHash`, постоянный **My Garage**, Handling/Drift/Stance, тюнинг, покраска, номера, бесконечный nitrous/топливо), **Story Flow (`220` именованных миссий / `266` узлов + каталог Script Stage из `105` записей, экран Active Story Nodes и пропуск узла `VISE::_FLOW_PASS_NODE`)**, **проигрыватель анимаций (48+ пресетов + свой dict/clip)**, **спавнер объектов в человеческом масштабе и сохранённые наборы пропов**, **смена модели NPC без вылетов, гардероб и защита сохранений** (**2 319** педов + **6 311** вещей гардероба с рандомайзером и блокировкой слотов), **742 проверенных сценария**, **117 единиц оружия** + **Fun Guns**, уровни **Training & Fitness**, **17 песочных игрушек**, **2 757 проверенных POI Леониды**, **базовые статы протагониста / бесконечный фокус / криминальный профиль / розыск / отношения Jason и Lucia**, **деньги кошелька, банка и нычки и переводы**, **свободная камера / фоторежим** (крен, FOV, заморозка мира, скрытие HUD), **профилировщик плагинов**, **родные подсказки DualSense/DualShock**, **9 языков** (`en`, `zh-CN`, `zh-TW`, `es`, `pt-BR`, `de`, `fr`, `ru`, `tr` + `plugins/locales/`), **5 тем** и **менеджер скриптов Luau прямо в игре**:

<table>
  <tr>
    <td align="center" width="49%">
      <img src="docs/assets/vise-menu-preview.png" alt="Меню VISE — тема Classic Blue" width="100%">
      <br/>
      <sub><strong>Classic Blue</strong> — палитра GTA по умолчанию + телеметрия на HUD</sub>
    </td>
    <td align="center" width="49%">
      <img src="docs/assets/vise-menu-vicedusk.png" alt="Меню VISE — тема Vice Dusk" width="100%">
      <br/>
      <sub><strong>Vice Dusk</strong> — неоновый закат + телеметрия на HUD</sub>
    </td>
  </tr>
</table>

---

## Технический обзор

**VISE** — полноценная моддинг-платформа для GTA VI (`1.0.2.1`) под лицензией MIT. В основе минимальное ядро (`vise_core.dll` / `libvise_core.so`), строго дополняемый **SDK на C11/C++20 (`ABI 1.7`)**, песочница **Luau (`0.748`)**, **двухслойный VFS**, **внутриигровая нативная консоль и живой трассировщик вызовов нативов** и готовый слой **совместимости с ViceHook `0.10.1` (подходит для Kerosene, 77 экспортов) и ScriptHook-VI**. Без патча exe, без файлов игры в комплекте, и у всех 6 поставляемых плагинов `.asi` статические импорты только из **`KERNEL32.dll`**.

| Опора | Возможности |
| :--- | :--- |
| **SDK на C/C++ (`ABI 1.7`) и хуки** | Строго дополняемый `ABI 1.0 -> 1.7`: живое кольцо лога хоста (`read_log`, `ABI 1.7`), хуки игровых функций (`register_hook` / `unregister_hook` с автоматическим трамплином x64, переписыванием RIP-relative, приостановкой потоков и снятием при выгрузке — [docs/hooks.md](docs/hooks.md)), кооперативные файберы (`ABI 1.4`), 2D-отрисовка HUD без ImGui, колбэки клавиатуры, колбэки паузы (`ABI 1.5`), двусторонняя шина JSON-событий C++ <-> Luau (`ABI 1.3`), `vise_menu_ext_v1` (`ABI 1.2`) и прямая C-таблица `vise_core_get_gameui_api` ([docs/ui/c-abi.md](docs/ui/c-abi.md)). |
| **Живой RE, консоль и трассировщик нативов** | Встроенная **нативная консоль** (`~`, `vise-console.asi`, [docs/native-console.md](docs/native-console.md)) со стримом `vise.log` (`ABI 1.7`), автодополнением по Tab на все **6 829 / 6 829** проверенных нативов `1.0.2.1`, живыми переменными `me`/`veh`/`pos`/`$last`, типизированной упаковкой аргументов и `peek` памяти под защитой от сбоев; плюс **живой трассировщик вызовов нативов** с нулевой ценой, пока выключен ([docs/native-tracer.md](docs/native-tracer.md)): и диспетчер скриптов игры, и вызовы модов, фильтр `unnamed_only` для ресёрча, allowlist/blocklist, троттлинг по хешу и дампы `.log`/`.jsonl`. Под этим **1 051** разобранное расхождение ABI, **648** безымянных нативов, доказанных по бинарнику, и поиск по [порталу базы нативов](https://letilav0.github.io/VISE/). |
| **Совместимость с ViceHook `0.10.1` (Kerosene) и SHVI** | Независимая MIT-реализация **`ViceHook.dll` (`0.10.1`, 77 экспортов, 31 старый ординал сохранён)**: настоящие GPU-текстуры DX12 (`createTexture`/`drawImage`), своя отрисовка оверлея ViceHook (шрифты DirectWrite, расширения `drawTextFont`/`drawPoly`/`drawImageAdd`), опрос хендлов спавна, мультимониторный `gameInView()`, приложения телефона, маркеры карты и состояние сюжета (`getFlowState` / `getFlowActiveNodes`). Внутри `plugins/` встроен загрузчик **ScriptHook-VI (`ABI 1.0–1.14`)** ([docs/compat-layer.md](docs/compat-layer.md)), автоматическое сосуществование с внешним `ViceHook.dll`, сохранение обычных `.asi`, стартовые примеры и заголовки для переезда с C/C++ ([docs/migrating-to-vise.md](docs/migrating-to-vise.md)). |
| **Luau с горячей перезагрузкой (`0.748`) и набор тестов модов** | Песочница `vise-luau.asi` (только `KERNEL32.dll`) и `libvise-luau.so`: `game_tick = frame` на 60+ FPS, `require()` из stdlib (`world_nav`, `mission_flow`, `npc_director`, `body_prop`, `ui_kit`, `debug_draw`, `spawn_hooks`), сохранение состояния при горячей перезагрузке (`vise.hot`), экспорт между модами (`vise.exports`), `vise.time`, `vise.story.*`, перехват спавна NPC и транспорта с изоляцией сбоев (`vise.spawn.*`, [docs/spawn-intercept.md](docs/spawn-intercept.md)), пространственный 3D-звук `.wav`/`.opus` (`vise.audio.play_at`), блобы сохранений сюжета на каждый мод (`save_get`/`save_set`), `VISE::_ADD_CASH` / `_CREATE_PED` / `_CREATE_VEHICLE` / `_CREATE_OBJECT` / `_START_GPS_ROUTE` / `_FLOW_RUN`, нижние субтитры по центру `VISE::_SHOW_SUBTITLE` / `_CLEAR_SUBTITLE`, гардероб с записью в сохранение `VISE::_WARDROBE_*`, пропуск активного узла `VISE::_FLOW_PASS_NODE`, **85 скриптов со строгой проверкой**, IntelliSense для VS Code (`sdk/vscode/`) и офлайн-**набор тестов модов** (`vise-manage test` + проверка в GitHub Actions, [docs/mod-testing.md](docs/mod-testing.md)). |
| **Нативный игровой UI, телефон, карта и радио** | Пауза в стиле Rockstar, строки настроек, уведомления и подсказки HUD, **свои многостраничные приложения iFruit (до 32) + живой холст RGBA8 на 60–144 FPS + нативные хуки звонка `UiCallScreen`** ([docs/ui/phone.md](docs/ui/phone.md)), свои строки фильтров карты паузы, вложенные группы, спрайты/стили/назначение блипов ([docs/ui/map.md](docs/ui/map.md)) и свои радиостанции ([docs/ui/radio.md](docs/ui/radio.md)). Динамическая подмена текста по хешу, который выбирает мод (`text_set` / `text_clear`), и стыковка жизненного цикла нативного телефона (`phone_screen_state` / `phone_overlay_set`). |
| **Ранний рантайм-VFS и стриминг** | `vise-vfs.asi` цепляется рано, при загрузке плагинов: слой 1 — подмена `mods/<mount>/<path>` (`fiDevice`), слой 2 — пофайловый стриминг RAGE9 в `mods/stream/` и регистрация моделей `.zdr` из `addon/` на старте, без перепаковки `.rpf` ([docs/vfs-modding-guide.md](docs/vfs-modding-guide.md)). |
| **Кроссплатформенное ядро, оверлей и ввод** | Нативный Windows x64 (прокси `xinput1_4.dll` + защита SEH от переполнения стека) и нативный Linux x86_64 (`LD_PRELOAD` `libvise_core.so` + защита сигналами POSIX); оверлей ImGui на DX12 с хуками `Present1`/`ResizeBuffers1`, нормализацией RTV/PSO `_TYPELESS`, сохранением SRV шрифта, отдельным кольцом на 8 кадров и самовосстановлением swapchain для **ReShade 6.8+ / RenoDX HDR / OptiScaler / Streamline / AMD FSR FG**; родная поддержка **PlayStation DualSense/DualShock через SDL3** и общий `vise-mnk.asi`. |
| **Живая проверка в игре и автотесты** | **Проверено вживую на `1.0.2.1`** на CNF-Larp, Larp, LarpCity, LARPSLOP, ReVIctory, Vesper, VIctory, VODKA и Linux (`xmem`) — см. **[матрицу живой проверки](docs/live-verification.md)** (**6 829 / 6 829** живых обработчиков нативов, `skipped=0`; оверлей DX12/ReShade/HDR/AMD FSR FG, DualSense через SDL3, ранний монтаж VFS, Story Flow и защита сохранений, блобы сохранений сюжета). Плюс CTest на Windows MSVC `/WX`, Linux GCC ASan+UBSan+LSan и Linux Clang `-Werror`, проверки целостности репозитория `11/11` и юнит-тесты CLI. |

<details>
<summary><strong>Подробная матрица реализации и схема архитектуры</strong></summary>

### Статус реализации

| Компонент | Статус | Проверка |
| :--- | :--- | :--- |
| Публичный ABI C11 (`1.7`) и SDK C++20 (`sdk/`) | **В игре, проверено** | Строго дополняемый ABI `1.0 -> 1.7` (`log_read`, `hooks`, `pause_menu`, `fibers`, `overlay_draw`, `keyboard`, `events`), стражи раскладки `_Static_assert` для C11 x64, `<vise_natives.hpp>` (6 829 констант), `<vise_game.hpp>`, `<vise_story.hpp>`, `vise_menu_ext_v1` ABI `1.2`, `vise_core_get_gameui_api`, заголовки совместимости ViceHook/SHVI (`sdk/compat/`), набор моддера для VS Code (`sdk/vscode/` + `sdk/luau/vise.d.luau` на 6 829 нативов) |
| Чистое ядро Windows (`core/` + `adapters/xinput1_4/`) | **В игре, проверено** | Inline-детур потока скриптов (`0x03DE2550`), буфер возврата AVX2 на 128 байт, проверка нативов по границам `.pdata` — **6 829 / 6 829** (`skipped=0`), оверлей DX12 `Present1`/`ResizeBuffers1` с самовосстановлением под ReShade 6.8+ / RenoDX HDR / OptiScaler, живой трассировщик нативов, файберы Win32, защита SEH с восстановлением переполнения стека через `SetThreadStackGuarantee`, прокси `xinput1_4.dll` на 7 ординалов |
| Нативное ядро Linux и Luau (`adapters/linux_preload/`, `plugins/luau/`) | **Проверено в CI (`ubuntu-latest`)** | Сборки ELF64 `libvise_core.so` и `libvise-luau.so` с `-Werror` и проверка экспортируемых символов, сканер PE64 по `/proc/self/maps`, мост `ms_abi` + AVX2 на 128 байт, детур `mmap` с W^X, ввод через `evdev` без X11, изоляция сбоев POSIX (`SIGSEGV`/`SIGBUS`/`SIGILL`/`SIGFPE`) с телеметрией `dladdr`, `vise.adapter.linux_portability` |
| Совместимость ViceHook и ScriptHook-VI (`compat/`) | **В игре, проверено** | Независимый MIT-`ViceHook.dll` `0.10.1` (77 экспортов) + встроенный загрузчик SHVI ABI `1.0–1.14`, сосуществование с внешним `ViceHook.dll` и проверка транзитивных импортов, CTest `vise.compat.*` и `vise.compat.stress.*` |
| Аудит нативов `1.0.2.1`, 13 глубоких RE-доков и карта ECS (`profiles/`, `docs/`) | **Разобрано на 100,0%** | Аудит **6 829 / 6 829** нативов в 58 пространствах имён + **13** глубоких справок по подсистемам + **1 051** расхождение ABI (`ragetools-diff-report.md`, `ragetools-pr-patches.json`) + **648** безымянных нативов за 3 прохода (`349` проход 1 + `110` проход 2 + `189` проход 3) + **494** аксессора фиксированных доменов (159 ID) и **357** полиморфных (68 глобальных ID) |
| Живые `vise-menu.asi` и `vise-console.asi` (`plugins/`) | **Собрано и проверено** | **402** транспорта (329 базовых + 73 пресета полиции, служб и армии + спавн по имени/`0xHash` + **My Garage**), **117** единиц оружия, **Training & Fitness** и **17 песочных игрушек**, **сохранённые наборы пропов**, **Story Flow** (`220` именованных миссий / `266` узлов + каталог стадий из `105` записей, экран Active Story Nodes), **защита сохранений**, проигрыватель анимаций **48+**, Handling/Drift/Stance, свободная камера/фоторежим, профилировщик плагинов, **9** языков + `plugins/locales/`, родные подсказки DualSense через SDL3, рандомайзер гардероба и блокировка слотов, криминальное досье/профиль/отношения, укреплённые деньги кошелька/банка/нычки и консоль на `~` (`vise-console.asi` с живой лентой `vise.log`); все 6 поставляемых `.asi` строго только на `KERNEL32.dll` |
| Рантайм Luau, 85 строго проверенных скриптов и набор тестов модов (`plugins/luau/`, `scripts/`, `hosts/mod-test/`) | **В игре, проверено** | `vise-luau.asi` (только `KERNEL32.dll`) и `libvise-luau.so` (Luau `0.748`) с `vise.hot`, `vise.exports`, `vise.time`, `vise.story`, `vise.spawn.*`, `vise.audio.play_at`, `vise.gameui`, `debug_draw`, геймплейными библиотеками (`world_nav`, `mission_flow`, `npc_director`, `body_prop`), **85** строго проверенными скриптами `.luau` (`validate-luau-scripts.py --strict --check`) и офлайн-раннером тестов модов `vise-mod-test` (`vise-manage test`) |
| Инструменты, примеры, портал разработчика и CI (`scripts/`, `examples/`, `site/`) | **Проверено в CI** | `vise-manage.{py,ps1,sh}` (`install`/`doctor`/`mods`/`toggle`/`mnk`/`diff`/`plugins`/`scripts`/`new-mod`/`test`/`lookup`/`validate`), `Install-VISE.cmd` (45+ раннеров и 8 лаунчеров), портал на GitHub Pages ([`site/`](site/)), **152** набора CTest для Windows и Linux (MSVC `/WX`, GCC ASan+UBSan+LSan, Clang `-Werror`) + целостность репозитория `11/11` и `83` юнит-теста CLI |

### Архитектура

```mermaid
flowchart LR
    subgraph WinLive["Windows x64 Runtime (Verified Live on 1.0.2.1)"]
        WinRunner["Windows Runner (45+ Forks / 8 Launchers)"] --> Proxy["xinput1_4.dll Proxy"]
        Proxy --> CoreDLL["vise_core.dll + SEH Guard + Native Tracer + DX12 Present1 Overlay"]
        CoreDLL -- "x64 Inline Hook (0x03DE2550)" --> ScriptThread["Game Script Thread + 6,829/6,829 Verified Natives"]
    end

    subgraph LinuxLive["Linux x64 Runtime (ubuntu-latest CI Verified)"]
        LinuxRunner["Linux Runner (xmem / Linux Vesper)"] -- "LD_PRELOAD" --> CoreSO["libvise_core.so (POSIX Signal Guard + ms_abi)"]
        CoreSO -- "W^X Inline Hook (0x03DE2550)" --> ScriptThread
    end

    subgraph Offline["Automated Test Suite (152 CTests — Win + Linux CI)"]
        OfflineHost["Offline Hosts (smoke / mod-test / sdk-host / dx12-fixture)"] --> OfflineCore["vise::offline_core"]
    end

    CoreDLL -- "C ABI 1.7" --> ViseMenu["vise-menu.asi (402 Vehicles, Missions, DualSense SDL3)"]
    CoreDLL -- "C ABI 1.7" --> ViseConsole["vise-console.asi (~ Live Native Console + Log Feed)"]
    CoreDLL -- "C ABI 1.7" --> ViseVfs["vise-vfs.asi (Early Layer 1 + Layer 2 Stream/Addons)"]
    CoreDLL -- "C ABI 1.7" --> Compat["ViceHook.dll (0.10.1 / Kerosene, 77 exports) + ScriptHook-VI Plugins"]
    CoreDLL -- "C ABI 1.7" --> NativeMods["plugins/*.asi (C11 / C++20)"]
    CoreSO -- "C ABI 1.7" --> LinuxMods["plugins/*.so (C11 / C++20)"]
    CoreDLL -- "C ABI 1.7" --> LuauASI["vise-luau.asi (KERNEL32-only)"]
    CoreSO -- "C ABI 1.7" --> LuauSO["libvise-luau.so"]
    OfflineCore -- "C ABI 1.7" --> NativeMods
    OfflineCore -- "C ABI 1.7" --> LuauASI
    OfflineCore -- "C ABI 1.7" --> LuauSO
    LuauASI --> Scripts["scripts/*.luau (Hot-Reload + GameUI + Spawn Hooks + 3D Audio)"]
    LuauSO --> Scripts
```

Устройство, правила времени жизни и внутренности движка GTA VI: [docs/architecture.md](docs/architecture.md), [docs/architecture/gta6-scarlett-ecs-reference.md](docs/architecture/gta6-scarlett-ecs-reference.md), [docs/abi.md](docs/abi.md), [docs/hooks.md](docs/hooks.md), [docs/natives-abi-1.1.md](docs/natives-abi-1.1.md) и [docs/linux-runner-guide.md](docs/linux-runner-guide.md).

</details>

---

## Быстрая установка и диагностика (`vise-manage`)

CLI на Python 3 без зависимостей (`scripts/vise-manage.py` через `vise-manage.ps1` / `vise-manage.sh`) ставит VISE аккуратно, смотрит здоровье раннера и `vise.log`, включает и выключает плагины и скрипты, собирает каркас нового мода, ищет по офлайн-каталогам нативов и ассетов `1.0.2.1` (`lookup`) и строго проверяет скрипты Luau (`validate`). См. [docs/installer-cli.md](docs/installer-cli.md) и [docs/getting-started.md](docs/getting-started.md):

```powershell
# Windows (VODKA / LarpCity / DILIH / ReVIctory) — пробная установка, установка, диагностика и офлайн-поиск нативов
.\scripts\vise-manage.ps1 install  --target "F:\gta6\VODKA" --bundle .\VISE-Runner-Bundle-0.6.0-windows-x64.zip --dry-run
.\scripts\vise-manage.ps1 install  --target "F:\gta6\VODKA" --bundle .\VISE-Runner-Bundle-0.6.0-windows-x64.zip
.\scripts\vise-manage.ps1 doctor   --target "F:\gta6\VODKA"
.\scripts\vise-manage.ps1 lookup   SET_PLAYER_WANTED_LEVEL
.\scripts\vise-manage.ps1 validate --strict --check
```

```bash
# Linux (PengVIn / xmem / Linux Vesper) — поставить архив, прогнать диагностику и запустить
./scripts/vise-manage.sh install --target /opt/xmem --bundle ./VISE-Linux-Runner-Bundle-0.6.0-linux-x64.tar.gz
./scripts/vise-manage.sh doctor  --target /opt/xmem
LD_PRELOAD=/opt/xmem/libvise_core.so /opt/xmem/xmem --game /path/to/game_scarlett_master.exe
```

---

## Написание мода

> **Только начинаете моддить на VISE?** Откройте **[быстрый старт моддера за 5 минут](docs/modder-quickstart.md)**: каркас с `--with-vscode`, переиспользование `scripts/lib/` через `require()` в песочнице и свои пункты в `vise-menu` за несколько минут. Все релизы и добавления ABI — в **[CHANGELOG.md](CHANGELOG.md)**.

### Генератор мода одной командой (C++20 / C11 / Luau)

Готовый к сборке мод на **C++20**, **C11** или **Luau** (сразу с `luau-lsp` для VS Code) одной командой: [`scripts/create-vise-mod.ps1`](scripts/create-vise-mod.ps1), [`scripts/create-vise-mod.sh`](scripts/create-vise-mod.sh) или `vise-manage new-mod --with-vscode`:

```powershell
# Windows (PowerShell) — -Language cpp | c | luau
.\scripts\create-vise-mod.ps1 -Name MyMod -Language cpp -OutDir .\my-mod -Author "YourName"
.\scripts\create-vise-mod.ps1 -Name MyLuauMod -Language luau -OutDir .\my-luau-mod -Author "YourName"
```

```bash
# Linux / Bash — --lang cpp | c | luau
./scripts/create-vise-mod.sh --name MyMod --lang cpp --out ./my-mod --author "YourName"
./scripts/create-vise-mod.sh --name MyLuauMod --lang luau --out ./my-luau-mod --author "YourName"
```

### Скрипты Luau (горячая перезагрузка + `require()` + `vise.menu` + 27+ проверенных скриптов)

Положите любой `.luau` в `scripts/` на Windows (`vise-luau.asi`, только `KERNEL32.dll`) или Linux (`libvise-luau.so`). Правки подхватываются на следующем отложенном тике, а ошибки синтаксиса и рантайма не роняют соседние скрипты. Готовые рецепты под `1.0.2.1` — в **[кулинарной книге Luau](docs/luau-cookbook.md)**. Скопируйте [`sdk/vscode/settings.recommended.json`](sdk/vscode/settings.recommended.json) и сниппеты из [`sdk/vscode/`](sdk/vscode/) (или передайте `--with-vscode` в `vise-manage new-mod`), чтобы `luau-lsp` видел все **6 829** нативов из [`sdk/luau/vise.d.luau`](sdk/luau/vise.d.luau), и прогоните статическую проверку до запуска:

```bash
python scripts/validate-luau-scripts.py --strict --check
```

Шесть модулей `require()` в песочнице лежат в [`scripts/lib/`](scripts/lib/) (`vise_helpers.luau`, `math_helpers.luau`, `vehicle_helpers.luau`, `menu_bridge.luau`, `prompt_helpers.luau`, `list_menu_helpers.luau`). Строго проверенных скриптов `.luau` — **27+** (полная таблица хоткеев в [`scripts/examples/README.md`](scripts/examples/README.md)), среди них:
- [`leonida_tour.luau`](scripts/examples/leonida_tour.luau) — обзорная экскурсия по 10 достопримечательностям Леониды, сверенным с бинарником `1.0.2.1`, с памятью `vise.storage` и рассылкой `vise.events`
- [`stunt_vehicle_plus.luau`](scripts/examples/stunt_vehicle_plus.luau) — ракетный буст, прыжок машины, мгновенный переворот, ремонт 6 шин и светошоу сирен и дальнего света
- [`storm_director.luau`](scripts/examples/storm_director.luau) — ураган на Vice Coast и волны Бофорта (`0`–`12`) со связкой `leonida_tour:arrived` у берега
- [`gravity_sandbox.luau`](scripts/examples/gravity_sandbox.luau) — гравитационные колодцы по направлению камеры (радианы `GET_GAMEPLAY_CAM_ROT`), невесомость и слоумо пули
- [`native_inspector.luau`](scripts/examples/native_inspector.luau) — живой инспектор сущности, координат, курса, модели и протагониста, с постоянными JSON-закладками и событиями `"inspector:snapshot"`
- [`protagonist_switcher.luau`](scripts/examples/protagonist_switcher.luau) — безопасное синхронное переключение Path A `Jason <-> Lucia` (`PLAYER::_CHANGE_PLAYER_TO_PED`, без риска вылета по TLS)
- А ещё [`super_powers.luau`](scripts/examples/super_powers.luau), [`session_logger_hud.luau`](scripts/examples/session_logger_hud.luau), [`freecam.luau`](scripts/examples/freecam.luau), [`chaos_guns.luau`](scripts/examples/chaos_guns.luau), [`world_director.luau`](scripts/examples/world_director.luau), [`vehicle_sandbox.luau`](scripts/examples/vehicle_sandbox.luau), [`ped_companions.luau`](scripts/examples/ped_companions.luau), [`vise_trainer.luau`](scripts/examples/vise_trainer.luau), [`custom_hud_example.luau`](scripts/examples/custom_hud_example.luau), [`heartbeat.luau`](scripts/examples/heartbeat.luau) и [`state_machine.luau`](scripts/examples/state_machine.luau).

```lua
if not vise.native.available() then
    vise.log("natives unavailable; running offline")
    return
end

vise.on_tick(function()
    if vise.input.just_pressed("F8") then
        local ok_h, h = pcall(vise.native.call, "CLOCK::GET_CLOCK_HOURS", "->i32")
        local ok_m, m = pcall(vise.native.call, "CLOCK::GET_CLOCK_MINUTES", "->i32")
        if ok_h and ok_m then
            local next_h = (h + 2) % 24
            pcall(vise.native.call, "CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", next_h, m, 0, false)
            vise.storage.set("last_hour", next_h)
            vise.events.emit("clock:advanced", { hour = next_h, minute = m })
            vise.log(string.format("Clock -> %02d:%02d", next_h, m))
        end
    end
end)
```

### Нативный плагин C++20 (`.asi` / `.so` с `<vise_game.hpp>` и `<vise_natives.hpp>`)

Идите по **[быстрому старту SDK на C/C++](docs/sdk-quickstart.md)**, соберите каркас через `create-vise-mod` или начните с двух готовых самостоятельных примеров на C++20 — [`examples/cpp-native-mod/`](examples/cpp-native-mod/) и [`examples/cpp-telemetry-hud/`](examples/cpp-telemetry-hud/). Они сидят на header-only [`<vise_game.hpp>`](sdk/include/vise_game.hpp) (`Protagonist`, `Player`, `Ped`, `Entity`, `Vehicle`, `Fire`, `Audio`, `Object`, `Graphics`, `Camera`, `Map`, `Streaming`, `Weapon`, `Inventory`, `Water`, `Clock`, `World`, `Task`):

```cpp
#include <vise_game.hpp>

namespace {

vise::Host g_host(nullptr);
vise_handle_t g_tick{};

void VISE_CALL on_tick(void*, double)
{
    const vise::game::NativeInvoker inv(g_host);
    if (!inv.ready())
        return;

    const auto player = vise::game::Player::local(inv);
    if (const auto veh = player.current_vehicle(); veh.valid()) {
        veh.add_mod_item("NITROUS_BOOST_BASIC"); // тюнинг 1.0.2.1 по хешу
        veh.repair();
    }
}

} // namespace

VISE_PLUGIN_ENTRY(const vise_host_api_v1* host, vise_plugin_info_v1* info)
{
    const vise::Host api(host);
    if (const auto status = api.check(); status != VISE_OK)
        return status;
    if (!api.has_capability("script_tick"))
        return VISE_ERR_NOT_SUPPORTED;
    if (const auto status = vise::fill_info(info, "example-asi", "0.2.0", "author");
        status != VISE_OK)
        return status;
    if (const auto status = api.register_tick(&on_tick, nullptr, &g_tick);
        status != VISE_OK)
        return status;

    g_host = api;
    g_host.log(VISE_LOG_INFO, "example-asi loaded");
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1* host)
{
    if (g_host.get() != host)
        return;
    g_host.unregister_tick(g_tick);
    g_host = vise::Host(nullptr);
}
```

<details>
<summary><strong>Пример плагина на чистом C11</strong></summary>

```c
#include <vise.h>
#include <string.h>

static const vise_host_api_v1 *g_host;
static vise_handle_t g_tick;

static vise_str_view_t str_view(const char *s)
{
    const vise_str_view_t v = {s, strlen(s)};
    return v;
}

static void VISE_CALL on_tick(void *user, double dt_seconds)
{
    (void)user;
    if (dt_seconds > 0.0)
        g_host->log(g_host->ctx, VISE_LOG_INFO, str_view("c11 tick"));
}

VISE_PLUGIN_ENTRY(const vise_host_api_v1 *host, vise_plugin_info_v1 *info)
{
    vise_status_t status;
    if (!vise_host_compatible(host))
        return VISE_ERR_ABI_MISMATCH;
    if (!info || !host->log || !host->register_tick || !host->unregister_tick)
        return VISE_ERR_INVALID_ARG;

    status = host->register_tick(host->ctx, on_tick, NULL, &g_tick);
    if (status != VISE_OK)
        return status;

    *info = (vise_plugin_info_v1){
        sizeof(*info), VISE_ABI_MAJOR, VISE_ABI_MINOR,
        str_view("example-c11"), str_view("0.2.0"), str_view("author")
    };
    g_host = host;
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1 *host)
{
    if (!g_host || host != g_host)
        return;
    host->unregister_tick(host->ctx, g_tick);
    g_host = NULL;
}
```

</details>

---

## Сборка и тестирование

**Что нужно на Windows x64:** Visual Studio 2022 (`MSVC 19.44+`), CMake `3.24+`.
**Что нужно на Linux x64:** GCC `11+` или Clang `14+` (C++20), CMake `3.24+`.

```powershell
# Windows x64 — полный набор (ядро, адаптеры, хосты, vise-menu.asi, Luau, оверлей DX12)
cmake -S . -B build -A x64 `
  -DVISE_BUILD_HOSTS=ON `
  -DVISE_BUILD_PLUGINS=ON `
  -DVISE_BUILD_ADAPTERS=ON `
  -DVISE_BUILD_LUAU_TESTS=ON `
  -DVISE_BUILD_LUAU_PLUGIN=ON `
  -DCMAKE_COMPILE_WARNING_AS_ERROR=ON

# Собрать и прогнать все 152 офлайн/ABI/fuzz/юнит CTest в Release
cmake --build build --config Release --parallel 4
ctest --test-dir build -C Release --output-on-failure --no-tests=error

# Целостность репозитория, валидатор Python, профилировщик и юнит-тесты CLI
python scripts/check-repo-integrity.py
python scripts/validate-luau-scripts.py --strict --check
python scripts/test-validate-luau.py
python scripts/test-luau-prof.py
python scripts/test-vise-manage.py
```

```bash
# Linux x64 — нативные libvise_core.so (LD_PRELOAD), libvise-luau.so, офлайн-хосты и все CTest Linux + Luau
cmake -S . -B build-linux -DCMAKE_BUILD_TYPE=Release \
  -DVISE_BUILD_HOSTS=ON -DVISE_BUILD_PLUGINS=ON -DVISE_BUILD_ADAPTERS=ON \
  -DVISE_BUILD_LUAU_PLUGIN=ON -DVISE_BUILD_LUAU_TESTS=ON \
  -DCMAKE_COMPILE_WARNING_AS_ERROR=ON
cmake --build build-linux --parallel 4
ctest --test-dir build-linux --output-on-failure --no-tests=error
```

<details>
<summary><strong>Выкладка на раннер, параметры CMake, отдельная упаковка и установка SDK</strong></summary>

#### Выкладка VISE в совместимый каталог раннера Windows x64

```powershell
# Обратимая выкладка по манифесту (копирует xinput1_4.dll, vise_core.dll, profiles, vise-menu.asi, vise-luau.asi, scripts)
powershell -ExecutionPolicy Bypass -File ./scripts/stage-victory-test.ps1 `
  -StageDir "F:\path\to\runner" -BuildDir build -Config Release -IncludeLuau -IncludeMenu

# Убрать только то, что выложил VISE
powershell -ExecutionPolicy Bypass -File ./scripts/stage-victory-test.ps1 `
  -StageDir "F:\path\to\runner" -Clean
```

#### Параметры CMake

| Параметр | По умолчанию | Описание |
| :--- | :---: | :--- |
| `VISE_BUILD_CORE` | `OFF` | Собрать статическую библиотеку `vise::offline_core` (и `vise::dx12_overlay` на Windows) |
| `VISE_BUILD_HOSTS` | `OFF` | Собрать офлайн-хосты тестов, набор CTest и фикстуру DX12 для Windows |
| `VISE_BUILD_PLUGINS` | `OFF` | Собрать нативные плагины (`hello.asi` и `vise-menu.asi` на Windows) |
| `VISE_BUILD_MENU_PLUGIN` | `ON` (Win) | Собрать трейнер `vise-menu.asi` с нуля, его юнит-тесты и CLI превью (нужен `VISE_BUILD_PLUGINS`) |
| `VISE_BUILD_VFS_PLUGIN` | `ON` | Собрать двухслойный VFS отдельных файлов и плагин `mods/stream/` (`vise-vfs.asi`, нужен `VISE_BUILD_PLUGINS`) |
| `VISE_BUILD_MNK_PLUGIN` | `ON` | Собрать общий плагин виртуального геймпада мыши и клавиатуры (`vise-mnk.asi`, нужен `VISE_BUILD_PLUGINS`) |
| `VISE_BUILD_ADAPTERS` | `OFF` | Собрать прокси Windows `xinput1_4.dll` + `vise_core.dll` или Linux `libvise_core.so` (`LD_PRELOAD`) |
| `VISE_BUILD_LUAU_PLUGIN` | `OFF` | Собрать `vise-luau.asi` (Windows) или `libvise-luau.so` (Linux), офлайн-хосты CLI и конфиг ZIP для CPack |
| `VISE_BUILD_LUAU_TESTS` | `OFF` | Включить офлайн-тесты Luau `0.748` с закреплением по хешу на Windows и Linux (нужен `VISE_BUILD_HOSTS`) |
| `VISE_ENABLE_IMGUI_OVERLAY` | `ON` (Win) | Вшить опциональный рендерер оверлея DX12 на Dear ImGui `v1.91.6` в `vise::dx12_overlay` |

#### Упаковка и проверка архивов

```powershell
# Отдельный офлайн-ZIP Luau + SDK (бинарники только на KERNEL32.dll)
cpack --config build/CPackConfig.cmake -C Release -B build/dist
./scripts/verify-offline-luau-package.ps1 `
  -Archive build/dist/VISE-Offline-Luau-0.1.0-windows-x64.zip `
  -BuiltPlugin build/plugins/luau/Release/vise-luau.asi `
  -BuiltDemo build/hosts/offline-demo/Release/vise-offline-demo.exe `
  -BuiltSdkHost build/hosts/offline-demo/Release/vise-sdk-host.exe

# ZIP-набор раннера Windows «положил и играешь» (каталог 1.0.2.1 на 6 829 нативов, vise-menu.asi и скрипты Luau)
powershell -ExecutionPolicy Bypass -File ./scripts/package-runner-bundle.ps1 -BuildDir build -Config Release
```

```bash
# Архив раннера Linux «положил и играешь» (libvise_core.so, libvise-luau.so, profiles, scripts)
./scripts/package-linux-bundle.sh --build-dir build-linux
```

#### Установка header-only SDK (`find_package(VISE 0.1 CONFIG REQUIRED)`)

```powershell
cmake -S . -B build/sdk
cmake --install build/sdk --prefix "C:/path/to/VISE-SDK"
```

</details>

---

## Структура репозитория

<details>
<summary><strong>Каталоги репозитория (<code>sdk/</code>, <code>core/</code>, <code>compat/</code>, <code>plugins/</code>, <code>scripts/</code>, <code>docs/</code>)</strong></summary>

| Путь | Назначение |
| :--- | :--- |
| [`sdk/`](sdk/) | Публичный ABI C11 `1.7` (`vise.h`), обёртка C++20 (`vise.hpp`), каталог 6 829 нативов (`vise_natives.hpp`), высокоуровневый SDK C++20 (`vise_game.hpp`, `vise_story.hpp`), заголовки переезда с ViceHook/SHVI (`sdk/compat/`), типы LSP для Luau (`sdk/luau/vise.d.luau`), набор моддера для VS Code (`sdk/vscode/`), конфиг пакета CMake |
| [`core/`](core/) | Статический `vise::offline_core` (сканеры, inline-хук, буфер возврата AVX2 на 128 байт, `vise.ini`, реестр нативов, живой трассировщик нативов, файберы Win32, кроссплатформенная защита от сбоев: SEH на Windows и POSIX на Linux, с телеметрией вылетов), оверлей ImGui на DX12 `Present1`/`ResizeBuffers1` и `vise_core.dll` |
| [`compat/`](compat/) | Независимый слой совместимости MIT: ViceHook (`ViceHook.dll` `0.10.1`, 77 экспортов, сосуществование с внешним загрузчиком) и ScriptHook-VI (`ABI 1.0–1.14`), плюс стресс-тесты |
| [`adapters/`](adapters/) | Прокси-адаптер Windows `xinput1_4.dll` (`adapters/xinput1_4/`) и нативный рантайм Linux `LD_PRELOAD` `libvise_core.so` (`adapters/linux_preload/`) |
| [`plugins/vise-menu/`](plugins/vise-menu/) | Трейнер первой стороны, MIT, написан с нуля (`vise-menu.asi`, только `KERNEL32.dll`): 402 транспорта (включая 73 пресета полиции, служб и армии) + My Garage, 117 единиц оружия, Training & Fitness, 17 песочных игрушек, сохранённые наборы пропов, Story Flow (`220` именованных / `266` узлов + каталог стадий из `105` записей, Active Story Nodes), защита сохранений, проигрыватель анимаций, Handling/Drift/Stance, свободная камера/фоторежим, профилировщик плагинов, 9 языков + `plugins/locales/`, родные подсказки DualSense через SDL3, рандомайзер гардероба, деньги кошелька/банка/нычки, живой HUD телеметрии, менеджер скриптов Luau |
| [`plugins/vise-console/`](plugins/vise-console/) | Внутриигровая нативная консоль (`vise-console.asi`, `~`): автодополнение по Tab на все 6 829 нативов, живые `me`/`veh`/`pos`/`$last`, типизированные аргументы, `find`, `hash`, `peek` памяти под защитой от сбоев |
| [`plugins/luau/`](plugins/luau/) | Штатный ограниченный плагин Luau `0.748` (`vise-luau.asi` только на `KERNEL32.dll` в Windows, `libvise-luau.so` в Linux: `vise.hot`, `vise.exports`, `vise.time`, `vise.spawn`, `vise.audio.play_at`, `vise.gameui`, `vise.events`, `vise.storage`, `vise.input`, `vise.native`, `vise.ui`, отложенная горячая перезагрузка) |
| [`plugins/vise-vfs/`](plugins/vise-vfs/) | Рано цепляющийся двухслойный VFS отдельных файлов и загрузчик подмены стриминга (`vise-vfs.asi`): слой 1 — виртуальная подмена `mods/<mount>/<path>` (`fiDevice`), слой 2 — пофайловый стриминг RAGE9 в `mods/stream/` и регистрация моделей из `addon/` на старте, без копирования `.rpf` |
| [`plugins/vise-mnk/`](plugins/vise-mnk/) | Общий плагин мыши и клавиатуры (`vise-mnk.asi`): два моста виртуального геймпада, `SDL3.dll` и `xinput1_4.dll`, сам уходит в ожидание на раннерах с родной мышью и клавиатурой и при аппаратном геймпаде, блокировка обзора на `F2`, живая настройка в меню (`plugins/vise-mnk.ini`) |
| [`plugins/hello-asi/`](plugins/hello-asi/) | Минимальный пример нативного плагина `.asi` |
| [`examples/`](examples/) | Самостоятельные примеры модов на C++20: [`examples/cpp-native-mod/`](examples/cpp-native-mod/), [`examples/cpp-telemetry-hud/`](examples/cpp-telemetry-hud/), [`examples/cpp-fiber-hud-mod/`](examples/cpp-fiber-hud-mod/), [`examples/cpp-hook-mod/`](examples/cpp-hook-mod/), [`examples/cpp-v032-messenger/`](examples/cpp-v032-messenger/) и примеры совместимости ViceHook/SHVI |
| [`profiles/`](profiles/) | JSON-профили сборки (`1.0.2.1.json`) и синхронизированный каталог нативов `1.0.2.1` на 6 829 записей (`natives.1.0.2.1.json`) |
| [`hosts/`](hosts/) | Офлайн-хост smoke, раннер тестов Luau `vise-mod-test`, обвязка CTest на 152 теста, `vise-offline-demo`, `vise-sdk-host` и отдельная фикстура DX12 |
| [`scripts/`](scripts/) | CLI `vise-manage.{py,ps1,sh}` (`install`/`doctor`/`diff`/`plugins`/`scripts`/`new-mod`/`test`/`lookup`/`validate`), `Install-VISE.cmd`, `Install-VISE.sh`, `stream-prop/`, `create-vise-mod.{ps1,sh}`, `validate-luau-scripts.py`, `check-repo-integrity.py`, модули stdlib ([`scripts/lib/`](scripts/lib/)) и **85** строго проверенных скриптов `.luau` ([`scripts/examples/`](scripts/examples/)) |
| [`site/`](site/) | Интерактивный портал разработчика на GitHub Pages (поиск по 6 829 нативам, 648 безымянных находок, обозреватель фреймворка и совместимости, таблицы ассетов/транспорта/оружия/карты/ECS) |
| [`docs/`](docs/) | Старт, быстрый старт моддера, ABI `1.7` и хуки, нативная консоль, живой трассировщик нативов, совместимость ViceHook/SHVI и переезд, перехват спавна, геймплейные библиотеки, тесты модов, GameUI/телефон/карта/радио, отчёт `ragetools` о расхождениях ABI на 100,0%, справка по ECS GTA VI и 13 глубоких RE-справок по подсистемам |

</details>

## Документация

### С чего начать и гайды по моддингу

| Роль | Гайд | О чём |
| :--- | :--- | :--- |
| **Игроки (мышь и клавиатура)** | [Мышь и клавиатура на ПК](docs/mnk-controls.md) | Бинды `vise-mnk.asi` на всех раннерах, ADS и мёртвая зона, фикс QTE на `X`, `plugins/vise-mnk.ini` |
| **Моддеры ассетов** | [Рантайм-VFS и стриминг](docs/vfs-modding-guide.md) | Слой 1 `vise-vfs.asi`: подмена `mods/<mount>/`, слой 2: пофайловый стриминг `mods/stream/` |
| **Скриптеры Luau** | [Кулинарная книга Luau](docs/luau-cookbook.md) | Рецепты горячей перезагрузки, безопасные вызовы нативов `1.0.2.1`, подменю `menu_bridge`, таймеры и упаковка |
| **Ассеты и Luau** | [Свои пропы](docs/custom-props.md) | `scripts/stream-prop` делает из OBJ модель пропа для `mods/stream/addon/`; `body_prop` вешает её на педа, на грудь или на любую кость |
| **Скриптеры Luau** | [Как тестировать мод](docs/mod-testing.md) | `vise-manage test` гоняет тесты мода офлайн на фейковой игре; готовая проверка GitHub для репозиториев модов |
| **Авторы плагинов на C/C++** | [Быстрый старт SDK на C/C++](docs/sdk-quickstart.md) | ABI `1.7` на C11/C++20, `find_package(VISE)`, `vise-sdk-host`, `<vise_game.hpp>`, `vise_menu_ext_v1` и `register_hook` |
| **RE и отладка** | [Нативная консоль](docs/native-console.md) и [живой трассировщик нативов](docs/native-tracer.md) | Консоль `~` по всем 6 829 нативам, `peek` памяти, живая трассировка `unnamed_only` и дампы `.jsonl` |
| **Перенос модов** | [Совместимость ViceHook и SHVI](docs/compat-layer.md) и [гайд по переезду](docs/migrating-to-vise.md) | Совместимость `.asi`/`.so` без переделки, сосуществование с внешним `ViceHook.dll` и шпаргалка переезда на C++ на одну страницу |
| **Авторы лаунчеров** | [Встройка в лаунчер и менеджер модов](docs/launcher-integration.md) | `vise-bundle.json`, `Install-VISE.cmd`, `vise-manage.py --json` и поиск папки раннера |

- [Быстрый старт моддера за 5 минут](docs/modder-quickstart.md) — каркас с `--with-vscode`, `scripts/lib/` через `require()` в песочнице, настройка `vise.ini` и свои подменю в `vise-menu`
- [История изменений](CHANGELOG.md) — полная история версий и сроки релизов
- [С чего начать](docs/getting-started.md) — установка Windows и Linux от начала до конца (`vise-manage` или ручное копирование), управление `vise-menu.asi` с клавиатуры и с Xbox/DualSense, запуск и проверка скриптов Luau, первый мод
- [Заметки к релизам (`v0.6.0`)](docs/releases/v0.6.0.md), [(`v0.5.2`)](docs/releases/v0.5.2.md), [(`v0.5.0`)](docs/releases/v0.5.0.md), [(`v0.4.0`)](docs/releases/v0.4.0.md), [(`v0.3.2`)](docs/releases/v0.3.2.md), [(`v0.3.1`)](docs/releases/v0.3.1.md), [(`v0.3.0`)](docs/releases/v0.3.0.md) и [(`v0.2.0`)](docs/releases/v0.2.0.md) — полная совместимость с Kerosene и выбор трейнера, PengVIn и `Install-VISE.sh`, Story Flow / гараж / наборы пропов / песочные игрушки, живой лог консоли в ABI `1.7`, `game_tick = frame`, `stream-prop`, многостраничные приложения телефона и строки фильтров карты, правки DX12/VFS/меню
- [Перехват спавна (`vise.spawn.*`)](docs/spawn-intercept.md), [геймплейные библиотеки](docs/gameplay-libs.md), [маршруты GPS](docs/gps-route.md) и [удобство моддера](docs/modder-dx.md) — хуки спавна NPC и транспорта с изоляцией сбоев, `world_nav`/`mission_flow`/`npc_director`, `VISE::_START_GPS_ROUTE`, профилировщик на каждый мод и `debug_draw`
- [Гайд по моддингу](docs/modding-guide.md) — генераторы каркаса в одну команду, API Luau (`require`/`menu`/`events`/`storage`/`input`/`stats`/`native`/`ui`), набор для VS Code (`sdk/vscode/`), статический валидатор, моды на C++20 `<vise_game.hpp>` и на C11, **грабли моддера GTA VI `1.0.2.1`**, `vise.ini` и диагностика вылетов
- [Установщик, доктор диагностики и CLI менеджера модов (`vise-manage`)](docs/installer-cli.md) — `install`, `doctor`, `diff`, `plugins`, `scripts`, `mods`, `toggle`, `mnk`, `new-mod`, `lookup`, `validate` и схемы автоматизации `--json`
- [Меню VISE (`vise-menu.asi`)](plugins/vise-menu/README.md) — управление, темы, дерево меню, команды сборки и тестов
- [VFS отдельных файлов и загрузчик подмены стриминга (`vise-vfs.asi`)](plugins/vise-vfs/README.md) — слой 1: подмена `mods/<mount>/<path>`, слой 2: пофайловый стриминг `mods/stream/` и аддоны (без копирования `.rpf`)
- [Стартовый набор модов Luau и библиотека хелперов](scripts/examples/README.md) — stdlib [`scripts/lib/`](scripts/lib/) и все показательные моды `.luau` с хоткеями
- [Справка по нативному игровому UI (`vise_gameui_api_v1` / `vise.gameui`)](docs/ui/README.md) — нативные уведомления HUD, подсказки, картинки, страницы предупреждений, строки паузы и настроек, обои и приложения телефона, колесо радио; динамический текст `text_set` / `text_clear` и жизненный цикл телефона `phone_screen_state` / `phone_overlay_set`
- [Хуки игровых функций (C ABI 1.6)](docs/hooks.md) — `register_hook` / `unregister_hook`: детур на C/C++ перед функцией игры по смещению в образе, со сверкой ожидаемых байт и автоматическим снятием
- [Пример хука игровой функции на C++20](examples/cpp-hook-mod/README.md) — самостоятельный `.asi` на C++20, который хукает обработчик `MISC::GET_GAME_TIMER` и считает, сколько раз игра его зовёт
- [Шаблон нативного мода на C++20](examples/cpp-native-mod/README.md) — самостоятельный шаблон `.asi` на C++20 с `<vise_game.hpp>` и `<vise_natives.hpp>`
- [Пример телеметрии на HUD, C++20](examples/cpp-telemetry-hud/README.md) — самостоятельный HUD телеметрии на C++20 без ImGui: радианы в компас, районы Леониды и юнит-тесты
- [Пример мессенджера телефона на C++20](examples/cpp-v032-messenger/README.md) — самостоятельный плагин на C++20 с `VISE::_ADD_TEXT_MESSAGE` и встройкой `vise_menu_ext_v1`
- [Гайд по раннеру Linux (`PengVIn` / `LD_PRELOAD`)](docs/linux-runner-guide.md) — `Install-VISE.sh` в один шаг, PengVIn на Proton и нативный ELF, сборка и запуск `libvise_core.so` и `libvise-luau.so` на Linux x86_64 (`PengVIn` / `xmem` / Linux Vesper)

### Реверс GTA VI `1.0.2.1` и каталоги нативов (13 глубоких бинарных справок)
- [Справка по ECS и архитектуре движка GTA VI `1.0.2.1`](docs/architecture/gta6-scarlett-ecs-reference.md) — VM `scrThread` (`0x03DE2550`), **494** аксессора ECS фиксированных доменов (159 ID) + **357** полиморфных (68 глобальных ID), хеши MM3-64 и JOAAT32, асинхронное создание транспорта, операции инвентаря, кошелька и оружия
- [Сводный отчёт о расхождениях ABI GTA VI `1.0.2.1` (`ragetools/vi-natives`)](docs/ragetools-diff-report.md) — разбор дизассемблера **6 829 / 6 829 (100,0%)** по 58 пространствам имён, **1 051** уникальное расхождение (**55** рисков вылета и переполнения, 119 правок 64-битных хешей, 109 заглушек NOOP/const, закрыты **11/11** случаев `signature-differs`)
- [Машиночитаемый патч ABI `vi-natives` (`ragetools-pr-patches.json`)](docs/ragetools-pr-patches.json) — детерминированный каталог JSON-патчей `vise.vi-natives-abi-audit.v1`, его собирает [`scripts/export-vi-natives-patch.py`](scripts/export-vi-natives-patch.py)
- [Отчёты о безымянных нативах, доказанных по бинарнику (648 за 3 прохода)](docs/re-deep/discovered-unnamed-natives.md) — **349** в проходе 1 (`244 HIGH` + `105 MEDIUM`), **110** в [проходе 2](docs/re-deep/discovered-unnamed-natives-pass2.md) (`86 HIGH` + `24 MEDIUM`) и **189** в [проходе 3](docs/re-deep/discovered-unnamed-natives-pass3.md) (`97 HIGH` + `92 MEDIUM`), плюс [пакет разбора кандидатов на повышение v0.3](docs/re-deep/promotion-candidates-v0.3.md)
- [Глубокий RE 1: каталог педов, 329 транспортов и карты Леониды](docs/re-deep/scarlett-1.0.2.1-assets.md) — 329 проверенных транспортов в 25 классах, мёртвый кольцевой буфер `SET_PLAYER_MODEL`, `PED::_CREATE_PED_OUTFIT` и точные границы Леониды (`X ∈ [-10156, +4712], Y ∈ [-8574, +10742]`)
- [Глубокий RE 2: смена игрока (`Jason <-> Lucia`), `PersChar` и тюнинг транспорта](docs/re-deep/player-swap-and-mods-1.0.2.1.md) — настоящее ядро смены (`0x01EBA830`), Path A и Path B, ловушка вылета `scriptResourceId = -1` и каталоги кучи смещений `CVehicleModComponent`
- [Глубокий RE 3: взрывы, радио и оружие/патроны](docs/re-deep/explosions-radio-weapons-1.0.2.1.md) — 69 записей `eExplosionTag` (59 сверены по двум хешам), 7 ячеек `FIRE::ADD_EXPLOSION`, 79 записей `RadioGenre` и радио-API `AUDIO::` на JOAAT32, реестры оружия и патронов
- [Глубокий RE 4: таймциклы, AnimPostFX, интерьеры / IPL и пропы](docs/re-deep/interiors-props-timecycles-1.0.2.1.md) — 17 хешей таймциклов, 39 хешей стека AnimPostFX, все 27 нативов `INTERIOR::`, IPL на 64-битном `MM3-64` и слот выравнивания `+0x28` у `OBJECT::CREATE_OBJECT`
- [Глубокий RE 5: розыск, диспетчеризация полиции и базовые ABI песочницы](docs/re-deep/law-peds-world-1.0.2.1.md) — потолок розыска в 6 звёзд (`0..6`, `CPedECS_C4A`, `CIncident`), ABI розыска `PLAYER::` по хендлу педа, `DispatchType` на 14 записей (K9/OnFoot/Plane), ловушка таймера истечения у `PED::SET_PED_ARMOUR` против брони на 6 зон и lock-free земля-Z с `alignas(16)`
- [Глубокий RE 6: камера, HUD / блипы / вейпоинты и стриминг моделей и мира](docs/re-deep/cam-hud-streaming-1.0.2.1.md) — 100 разобранных нативов `CAMERA::`/`MAP::`/`HUD::`/`STREAMING::`, повороты в радианах против FOV в градусах `[1..130]`, грязные флаги в хвосте `SET_CAM_COORD`/`ROT`, ловушка неупакованного `f32` у `HUD::_SET_NEW_WAYPOINT_AT_COORD` и неверное имя `NEW_LOAD_SCENE_STOP`
- [Глубокий RE 7: физика транспорта, handling, nitrous/топливо, двери/стёкла и свет](docs/re-deep/vehicle-physics-controls-1.0.2.1.md) — 90 разобранных нативов `VEHICLE::`, нормализованные `[0..1]` здоровье двигателя/кузова/бензина и грязь, `SET_VEHICLE_LIGHTS` только `1/2`, несколько баков и nitrous в `CVehicleECS_C12`, 10 вынутых таблиц `parEnumData` (`eVehicleClass` `0..29`)
- [Глубокий RE 8: инвентарь, лимиты слотов оружия, деньги/кошелёк и боевые читы](docs/re-deep/inventory-weapons-combat-1.0.2.1.md) — 97 нативов `INVENTORY::`, потолки ношения 2 длинноствольных / 2 короткоствольных (`_SET_LONGARM_CARRY_LIMIT` `2..50`), кошелёк/банк/нычка `PATHSET_PLAYER_CURRENCY*` (`MONEY::` убран), нативные читы разрывных и зажигательных патронов в `CPlayerInfo+0x10A`, поломка `SET_AMMO_IN_CLIP` на `Guid*` и модификатор урона только на входящий `_SET_TOTAL_PED_DAMAGE_MODIFIER`
- [Глубокий RE 9: погода, ветер, мокрота, часы и вода/океан](docs/re-deep/weather-time-water-1.0.2.1.md) — 64 натива погоды, ветра и мокроты в `MISC::`, единый `SET_WEATHER_TYPE` на 7 аргументов, осиротевший `SET_RAIN`, неверно названный `SET_WIND_DIRECTION` как подмена мокроты, `CLOCK::SET_CLOCK_TIME` на 4 аргумента (день по умолчанию 2 часа), волны Бофорта (`-1..12`) и глобальный сдвиг высоты воды Flood Leonida
- [Глубокий RE 10: флаги конфига и боя педа, ragdoll/Euphoria и задачи анимаций/сценариев](docs/re-deep/ped-flags-anims-tasks-1.0.2.1.md) — 1 116 флагов `ePedScriptConfigFlags` (`6=Seatbelt`, `51=PreventAutoShuffle`, `209=NoCriticalHits`, `211=DrownsInWater`, `540=InfiniteStamina`), удаления `SET_PED_RESET_FLAG` и `TASK_PLAY_ANIM`, `eCombatAttributes` (`163` записи), словари анимаций `JOAAT32` и ловушки ABI сценариев и задач
- [VFS RAGE9 `fiDevice`, `RawStreamer` и `strPackfileManager` (`1.0.2.1`)](docs/re-deep/rage9-fidevice-vfs-1.0.2.1.md) — справка по слою 1: `fiDevice::GetDevice` / vtable `fiDeviceLocal` на 81 слот, и по слою 2: RVA `RawStreamer::sm_Instance`, `fiCollection` и `strPackfileManager::RegisterStreamingFile`
- [Гардероб, модели педов и спавнер объектов (`1.0.2.1`)](docs/re-deep/wardrobe-ped-models-1.0.2.1.md) — сверенная справка ABI на 36 нативов, перечислители объектов и педов `g_RawPedPool` и `CModelInfo`, каталоги пресетов/вещей/китов `COutfitManager` и разбор мёртвого кольцевого буфера `SET_PLAYER_MODEL`. Нативы инвентаря одежды с записью в сохранение: `VISE::_WARDROBE_ITEM_COUNT`, `_WARDROBE_GET_ITEM`, `_WARDROBE_HAS_ITEM`, `_WARDROBE_ADD_ITEM`
- [Синхронизация каталога нативов GTA VI (`ragetools/vi-natives`)](docs/ragetools-sync.md) — как синхронизировать, уровни уверенности, `vise_natives.hpp` и `vise.d.luau`
- [Нативы GTA VI `1.0.2.1`, сверенные по дизассемблеру](docs/natives-verified-1.0.2.1.md) — краткая сводка и указатель всех 9 кусков дизассемблера подсистем в [`docs/re-shards/`](docs/re-shards/)

### Внутренности фреймворка и проверка
- [Матрица живой проверки (`v0.6.0`)](docs/live-verification.md) — проверенные раннеры Windows (`CNF-Larp`, `Larp`, `LarpCity`, `LARPSLOP`, `ReVIctory`, `Vesper`, `VIctory`, `Vodka`) и Linux (`xmem`) и матрица возможностей в живой игре
- [Story Flow и защита сохранений](docs/story-flow.md) — 266 узлов графа сюжета (`220` именованных миссий), скриптовый API `vise.story.*`, осмотр активных узлов и `VISE::_FLOW_PASS_NODE` (экран Active Story Nodes в меню VISE), защита сохранения при маскировке под NPC
- [Нативы и вызов интерфейсов (`C ABI 1.1`)](docs/natives-abi-1.1.md) — спецификация дополняемой раздачи нативов и типизированных интерфейсов и формат JSON-карты нативов
- [Обзор архитектуры](docs/architecture.md) — модель процесса, порядок загрузки, профили, хук потока скриптов и устройство оверлея
- [Спецификация C ABI](docs/abi.md) — версии, соглашения о вызове, контракт входа и выгрузки, хендлы и представления строк
- [Гайд по встройке в раннер](docs/runner-integration.md) — раскладка `xinput1_4.dll` «положил рядом», жизненный цикл загрузки отображённого PE, заметки хоста DX12 и обратимая выкладка
- [Контракт офлайн-ядра](core/README.md) — владение сессией, внутренности ядра, изоляция сбоев, хост оверлея DX12 и рантайм `vise_core.dll`
- [Офлайн-хосты тестов и фикстура DX12](hosts/README.md) — запуск CTest, диагностические фикстуры, тесты оверлея и vtable, окно DX12
- [Плагин Luau и демо на Windows](plugins/luau/README.md) — быстрый старт, семантика горячей перезагрузки, пределы `WAIT` и внешние сборки SDK
- [Чеклист офлайн-релиза](docs/offline-release-checklist.md) — шаги проверки кандидат-пакетов Windows x64
- [Как участвовать](CONTRIBUTING.md) — локальный процесс, правила кода и чеклист pull request

---

## Благодарности и правовые заметки

- **reditec** ([SparkIV](https://github.com/reditec/SparkIV) и [OpenRage](https://github.com/reditec/openrage), MIT) — открытое исследование обработчиков нативов GTA VI `1.0.2.1` и таблицы RVA, сведённые с проверкой дизассемблера x64 в VISE.
- **ragetools** ([vi-natives](https://github.com/ragetools/vi-natives) и [rage.tools](https://rage.tools/#/gta6/natives)) — канонические имена нативов GTA VI, пространства имён и метаданные уверенности, синхронизированные по всем 6 829 обработчикам `1.0.2.1`, сверенным с бинарником.
- **ikt32** ([GTAVMenuBase](https://github.com/ikt32/GTAVMenuBase), MIT) — пропорции классического меню взаимодействия GTA и ориентир по UX для рендерера [`vise-menu.asi`](plugins/vise-menu/), написанного с нуля.
- **ACDevkit** ([Kerosene](https://github.com/ACDevkit/Kerosene) и [ViceHook](https://github.com/ACDevkit/ViceHook), MIT) — схемы асинхронного спавна педов через TLS task-token, на которых держится смена модели NPC без вылетов, плюс уровни Training & Fitness и песочные игрушки, перенесённые в меню VISE под MIT.
- **joeplenty** ([menyoo-dx12](https://github.com/joeplenty/menyoo-dx12), MIT) — живой `g_ObjectPool` (`0x0ABBE2E8`) и отбор пропов по AABB в человеческом масштабе для спавнера объектов.
- **shyncf-source** ([gta6-runtime-hashes](https://github.com/shyncf-source/gta6-runtime-hashes)) — живой дамп памяти рантайма 1.0.2.1: POI и магазины Леониды, хеши подписей и 742 сценария NPC, сверенных с реестром. Всё это в каталогах World POIs и Scenarios меню VISE (официальные подписи `en-US` взяты из текстовой таблицы 1.0.2.1).
- **ApolloVulpez** ([QuicksilverVI](https://github.com/ApolloVulpez/QuicksilverVI), MIT) — сверенные с бинарником `1.0.2.1` хуки интегратора физики, решателя контактов, отката поворота, потолка скорости коллайдера и шага анимации. На них стоит нативный для движка быстрый бег в меню VISE.
- **Dear ImGui** ([ocornut/imgui](https://github.com/ocornut/imgui), MIT) и **Luau** ([luau-lang/luau](https://github.com/luau-lang/luau), MIT) — встроенная отрисовка UI и песочница скриптов.
- **Сообщество** — официальный [сервер VISE в Fluxer](https://fluxer.gg/qVj9nZUv): помощь, чужие скрипты и новости релизов.
- VISE собран строго для **офлайн-одиночной игры** по [лицензии MIT](LICENSE). В этом репозитории нет бинарников игры, ассетов, дампов, ключей и слоёв совместимости. Нужна легальная копия игры.

---

## Поддержать разработку

VISE бесплатен и открыт, лицензия MIT. Если хотите поддержать дальнейшую работу, можно кинуть крипту, это необязательно:

- **USDT (BEP-20 / BNB Smart Chain):** `0x27B959eFc6901b918d0Dd203A33DbeE77a98B44F`
