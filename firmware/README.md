# 固件放置目录

本仓库**不分发**预编译固件，请从上游 release 获取：

- 上游仓库：https://github.com/UnicornLZY/nrf52840-wireless-dap
- 推荐版本：`firmware/wireless_daplink_v7.1.1_hs_pins.uf2`
- SHA-256：`DF75B665A46E785687AA5C3ADA72A59F72C4D0AF798E56C74A79405C56D514B1`

下载后放到本目录，然后：

```bat
cd ..\dfu-serial
flash.bat ..\firmware\wireless_daplink_v7.1.1_hs_pins.uf2
```

> `*.uf2` 已在 `.gitignore` 之外，如果你想让仓库自带固件，自行调整。
