# PinKana

在一个鼠须管方案里，用全拼输入中文，用罗马字引用日文。候选词在官方鼠须管的竖排窗口中显示。候选窗打开时，`Tab` 或 `]` 移到下一项，`[` 移到上一项，空格确认高亮项。刚输入时首项高亮，回车提交原始字母，适合输入短英文。移到其他候选后，回车确认高亮项；移回首项则恢复提交原文。单击 Shift 可切换中英，按住 Shift 输入符号会保持当前模式。中文标点模式下，`Shift+6` 输入「……」，`Shift+-` 输入「——」，`;` 输入「；」，单击反斜杠 `\` 直接输入顿号「、」，单击 Esc 下方的反引号键输入间隔号「·」。问号、感叹号、冒号、圆括号和成对引号按中文标点输入。书名号和其他有多个写法的符号会显示候选，按空格确认。默认使用雾凇拼音和日语词库，长句可接本机 Mozc。当前测试基线为 Apple Silicon、鼠须管 1.1.2、librime 1.16.0 和 swiftol/Rime_Config 的 `8e61fd1`。

按 `F4` 打开菜单，按 `4` 切换简繁。第 4 项显示当前状态「简」或「繁」。繁体模式下，中文拼音 `xuesheng`、`guoji` 可输入「學生」「國際」，日语罗马字 `gakusei`、`kokusai` 可输入「学生」「国際」，两种语言可以交替输入。

日语拨音「ん」可以用 `nn` 输入。例如 `nn` 加空格上屏「ん」，`nihonn` 加空格上屏「日本」。`kannji` 的候选包含「かんじ」和「漢字」。`konnichiha` 和 `konnnichiha` 都可以输入「こんにちは」。

`konnsyuu`（こんしゅう）可以直接输入「今週」。如果先选「コン」，两个 `n` 会一起确认，余下的 `syuu` 可以选「しゅう」或「週」。输入短音 `konnsyu` 时保留「こんしゅ」，启用长音补全时也会提供「今週」。

在元音或 `y` 前也可以用 `nn` 明确输入「ん」。例如 `honnyaku`（ほんやく）输入「翻訳」，`honnyakusha` 输入「翻訳者」。有两种常用读法时，候选里会同时列出，例如 `konnyaku` 可以选「こんにゃく」或「婚約」（こんやく）。

「つ」可以写作 `tsu` 或 `tu`，在词首、词中和词尾都能查词。例如 `tsuki / tuki` 输入「月」，`matsuri / maturi` 可选「祭り」，`natsu / natu` 输入「夏」。单独输入 `tu` 时，首屏同时提供「图」「土」和「つ」。

在普通罗马字模式下，`x` 和 `l` 都可以输入小假名。例如 `xa / la` 输入「ぁ」，`xyu / lyu` 输入「ゅ」，`xtu / ltu / xtsu / ltsu` 输入「っ」，候选中也有对应片假名。词里可以直接这样拼，例如 `kixtute / kiltsute` 输入「切手」，`texisshu` 输入「ティッシュ」。

## 在这台 Mac 试打

在项目根目录运行：

```sh
./scripts/try.sh
```

这是隔离的终端试打器。逐行输入 `nihao`、`Space`、`soudayo`、`Space`、`nihao`、`Space`，可依次看到「你好」「そうだよ」「你好」。输入 `haha` 后可在首屏选择「哈哈」「母」或「はは」。每行回车后显示候选；`BackSpace` 退一个字母，`Clear` 取消组合，Ctrl-D 退出。可以把同样的步骤作为参数传给脚本。

试打器使用 `.work/Rime` 保存个人学习记录。如果已构建原生转换器，它会在试打期间启动本地桥接。用 `PINKANA_BASE_ONLY=1 ./scripts/try.sh` 单独试词库版。每个试打器应独占该用户目录。

## 在新开发目录复现

需要 Python 3.9 或更新版本和 Xcode Command Line Tools。项目代码在根目录的 `rime/`、`native/` 和 `scripts/` 中。

```sh
git clone https://github.com/Ya-yadesu/rime-pinkana.git
cd rime-pinkana
git clone --recurse-submodules --shallow-submodules https://github.com/rime/squirrel.git
git -C squirrel checkout 5304e30
git -C squirrel submodule update --init --recursive
```

试打器优先使用已安装的 `/Library/Input Methods/Squirrel.app`，也可用环境变量 `SQUIRREL_APP` 指定应用路径。隔离运行可从官方发行包提取应用：

```sh
mkdir -p .work
curl -fL https://github.com/rime/squirrel/releases/download/1.1.2/Squirrel-1.1.2.pkg -o .work/Squirrel.pkg
echo '614746013212937623d5bbab9901e9c43d1ec937aa32307d6b6092a05e308287  .work/Squirrel.pkg' | shasum -a 256 -c -
pkgutil --expand-full .work/Squirrel.pkg .work/unpacked
ditto .work/unpacked/Payload/Squirrel.app .work/Squirrel.app
./scripts/try.sh nihao Space soudayo Space
```

首次部署编译中日词库。这一版本的编译索引约为 711 MiB。默认方案沿用上游的 `rime_ice_japanese` 标识，在方案列表中显示为 PinKana。候选窗隐藏上游用于语言判断的内部注释。

## 原生 Mozc 和回归检查

```sh
./scripts/build-mozc.sh
./scripts/try.sh yamadasanhakaerimashita
python3 scripts/mozc_bridge.py .work/Rime --query やまださんはかえりました
python3 tests/check.py
```

构建脚本在 `.work` 内获取固定版本的 fcitx5-mozc 构建文件、Google Mozc、Abseil 和 Protobuf，编译 arm64 主机上的原生 `converter_main`。数据使用 swiftol 随附的 OSS Mozc 词典。仅检查基础版可运行 `python3 tests/check.py --base-only`。检查使用空白学习记录，逐键取候选，并核对真实空格和数字键的上屏结果。

Mozc 在完整罗马字且首选需要拼句或仅覆盖前缀时参与排序。桥接复用上游 Lua 的 `mozc_v2_mailbox` 和 `KANA:` 请求。每条候选使用 Mozc 的分段结果，除默认转换外，还提供只替换一个分段的整句写法。例如可以直接从「山田さんは帰りました」选择「山田さんは返りました」。当前实现支持这种候选选择，手动移动分段边界和连续锁定多个修改仍待实现。桥接退出后可继续使用词库版。

## 系统输入框

在新用户配置上，可运行 `python3 scripts/prepare.py "$HOME/Library/Rime"` 准备鼠须管数据，再在鼠须管菜单选择「重新部署」。脚本要求目标目录尚未存在。已有配置时，请先在单独目录生成并比较文件。原生转换器可用 `/usr/bin/python3 scripts/install-bridge.py` 安装到当前账户。该脚本将可执行文件和词典复制到 `~/Library/Application Support/PinKana`，并用 LaunchAgent 在登录时启动。用 `launchctl print "gui/$(id -u)/org.rime.pinkana.mozc"` 可查看状态。手动试运行也可用 `python3 scripts/mozc_bridge.py "$HOME/Library/Rime"`，同一个用户目录同时只运行一个桥接。

在输入菜单选择「鼠须管」，再输入 `nihao → soudayo → nihao`，每次按空格确认。若首次安装后输入菜单已经启用鼠须管，但系统无法选中它，按官方安装器提示注销并重新登录。
