<!-- source: https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
     final:  https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
     fetched: 2026-11-24 08:01:56
     content-type: text/html; charset=utf-8
     bytes: 158795 -->

# GoPro HERO13 Black - Review & Teardown – HYPOXIC

GoPro HERO13 Black - Review & Teardown – HYPOXIC

[IMG: HYPOXIC]

Photo and Video Accessories for Action Sports  Sign in [Sign in](https://gethypoxic.com/customer_authentication/redirect?locale=en&region_country=PH) or Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE2LCJuYmYiOjE3OTU0OTY1MTZ9.mlOsR1DELqj8VFqTx4qV6DMUXaFi8kzgm3hLAy-C2H4)

Search     Cart 0  [Cart 0](https://gethypoxic.com/cart)

Search

-  Home [Home](https://gethypoxic.com/)

-  Shop [Shop](https://gethypoxic.com/products)

-  Camera Safety [Camera Safety](https://gethypoxic.com/pages/camera-safety)

-  Photos [Photos](https://gethypoxic.com/pages/hypoxic-trunk-photography)

-  Services [Services](https://gethypoxic.com/pages/hypoxic-services)

-  Blog [Blog](https://gethypoxic.com/blogs/technical)

-  Support [Support](https://gethypoxic.com/pages/hypoxic-and-turnedon-support)

-  Distributors [Distributors](https://gethypoxic.com/pages/dealer-list)

- Sign in [Sign in](https://gethypoxic.com/customer_authentication/redirect?locale=en&region_country=PH)

- Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE2LCJuYmYiOjE3OTU0OTY1MTZ9.mlOsR1DELqj8VFqTx4qV6DMUXaFi8kzgm3hLAy-C2H4)

Menu

Cart  [Cart](https://gethypoxic.com/cart)

Home [Home](https://gethypoxic.com/) › Technical [Technical](https://gethypoxic.com/blogs/technical) › GoPro HERO13 Black - Review & Teardown

# GoPro HERO13 Black - Review & Teardown

Posted by Mark Kirschenbaum on Sep 09, 2024

# GoPro HERO13 Black "Shipstern"

As in years past, this article is a quick and dirty rundown on the GoPro’s latest offering: the GoPro HERO13 Black. The article mainly focuses on the hardware, but touches on the firmware changes, and features that should be highlighted. I point out my opinions where they exist, but this article's purpose is to be a factual review on GoPro's latest offering. Top Level:

- $299.99usd with subscription
$399.99usd full retail

-  New Motherboard HW Version: 335-32185-000-4

-  71.8W x 50.8H x 33.6Dmm at 154 grams
(Same dimensions as HERO[9-12] Note the protection lens has changed)

- Camera ID: 65 Model: H24.01 Codename: ShipStern

- FCCID: CNF-CPSS1 [CNF-CPSS1](https://fccid.io/CNFCPSS1) (NEW)

-  GoPro HERO13 User Manual [GoPro HERO13 User Manual](https://gopro.com/help/productmanuals)

See all GoPro Cameras in our GoPro Camera Database [GoPro Camera Database](https://github.com/hypoxic/GoPro-Research/blob/master/README.md#gopro-camera-database)

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/hero13_square_Screenshot_2024-09-05_133720_600x600.png?v=1725568668]

## Hardware Changes

-  New Wifi Chipset via PCIe vs USB Faster downloads, hopefully fewer Qualcomm bugs, and better Bluetooth audio support. (Wifi 6E, BLE 5.3)

-  New Motherboard designed for heat dissipation

-  Battery: New form factor Enduro HERO13 battery (1900mAh vs 1720mAh)

-  GPS Is Back Refresh rate is 10hz. Supports GPS9 only.

-  Lens Detection System Two hall effect sensors detect up to 63 lenses

-  New protection lens cover It's a ~1mm bigger

-  Possible buck power supply fix for overclocking DSP. This is how the GP2 can now encode 400FPS. I need to research if this was used on the HERO11-12.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/battery_480x480.png?v=1725568868]

## Presets usability update rocks!

This is the one feature that I feel was glossed over in many reviews. The presets are now extremely powerful!

- Customizable naming. For example "Wide Comp." is 1080P60 Linear, low bitrate, wide, no shortcuts enabled, with screen locked, and beeps on for competition jumps. Boogies and ground shots will now have exact names vs “Air” and “Snow” as in past cameras.

- Ability to setup "dashboard" settings with presets. This allows you to link beeps, locking of the screen, LEDs, and other dashboard settings within the preset itself.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/Photo_Sep_09_2024_10_56_58_PM_480x480.jpg?v=1725940997]

Overall this preset update makes the camera so much easier to use in professional settings.

## Firmware Features

Most of these features could run on the GoPro HERO10 and HERO11 but the super slow motion may go into thermal protection and/or does not have enough power to run the processor that quick.

- Code Refactoring After spending sometime researching the binary, I can tell a ton of work has been done to make this camera more reliable. The complex mutex systems is mostly gone, asserts have been reworked, and it just appears overall cleaner. Nice work team!

- Bluetooth audio microphone support Hopefully they will roll this fix into the HERO12, as now the GoPro HERO13 supports Bluetooth microphones only, not just headsets.

-  SuperSlow Motion GoPro now boosts the power supplied and overclocks the GP2 to perform the superslow motion on the HERO13. It's not just from thermal mitigations.

-  HDR HLG Video HDR is apparently better. "Broadcast-standard 10bit and Rec. 2100 color space and a wider color gamut than HDR alone."

-  Completely revamped WiFi and Bluetooth code Supporting the new Wifi Chipset offers faster downloads and hopefully better reliability. The whole bluetooth "BSAServer" has been rewritten so hopefully we don't run into as many bugs as before.

- Audio "Voice" Filtering

-  Socionext Middleware Was not updated from the HERO12.

## Disappointments

Besides the thermal mitigations, PCIe WiFi chip, and battery, this is a GoPro HERO11. The following is still the same:

- Still using GP2 Processor

- Still using Sony IMX677L Sensor

- Still using same power hungry displays

## Hypersmooth Framing Issues

I will compare the stabilization today using a ringsight and see if formations still stick to edges on carves like they do on the HERO11 and 12. Hopefully they fixed these issues on the HERO13.

UPDATE: It seems this is fixed or at least a lot better!

## Lenses

The lenses now have a possible two magnets embedded into their body. Each of these locations can either have the magnet implanted north, south, or removed. This gives the possibility of 2^6 combinations or 63 lens combinations detected by the two hall effect sensors. The lack of detection is no lens.
[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/IMG_0662_480x480.jpg?v=1725991076]

The two magnets on the lens are circled.

### Protective Lens is wider but thinner!

The stock protective lens is different on this camera.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/Photo_Sep_09_2024_8_26_25_PM_1_240x240.jpg?v=1725931679]

About a millimeter wider as seen by the old protective lens on top of the new.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/Photo_Sep_09_2024_8_26_25_PM_240x240.jpg?v=1725931679]
Yet slightly thinner. Old GoPro lens placed next to the new installed on the HERO13.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/Photo_Sep_09_2024_8_16_29_PM_480x480.jpg?v=1725931679]
Luckily it fits in most mounts provided they have some flex and/or tolerance. You can see how it bows out slightly around the GoPro HERO13 on the Skydive Parts G35 dualmount.

### Ultra Lens Mod $99.99 (MAX 2.5)

This is the exact same lens as the MAX 2.0 but with the magnets.

### Macro Lens Mod $129.99

4x zoom with a manual focus ring from 4.33in (11cm) to 2.46ft (75cm)

### ND filters $69.99 (ND4, ND8, ND16, ND32)

Camera will warn you if the ND filter is not correct for the lighting.

### Anamorphic Lens Mod $129.99

Shoot with no wide angle lens curve distortion. Will add 21:9 aspect ratio.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/anamorphic_480x480.png?v=1725568797]

## New Accessories

### Contacto Magnetic Door and Power Cable Kit $79.99

Has USB connectivity as well as charging.
Three cables 3.9ft (1.2m), 1.6ft (0.5m), & Volta adapter
Possible HEROBUS 2.0 connectivity for use with Volta.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/magnet_480x480.png?v=1725568754]

### Magnetic Latch Mount $24.99

GoPro HERO13 Black now has two recesses that this mount clasps into. Although a copy of a third party accessory, this will latch in stronger due to the finger and body modification.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/magnetic_latching_mount_Screenshot_2024-09-05_134513_480x480.png?v=1725569147]

###

## E-Waste

In my opinion, GoPro again made it clear that they do not care about the environment with this product launch. Providing firmware updates to their existing products while keeping this product in R&D until the new sensor was completed would have hit the market better. I feel most people who don't encounter thermal issues, are going to wait for the GoPro HERO14 and the new sensor.

## Design Wins

Besides the battery, wifi, and hall effect sensors, this is the same as the GoPro HERO11! GoPro loves to sell the same camera year after year with only software changes. Check out our GoPro Camera Database [GoPro Camera Database](https://github.com/hypoxic/GoPro-Research/blob/master/README.md#gopro-camera-database) if you like to see this for yourself.

Purple is unconfirmed thus far, but likely

|
Socionext M20V
GoPro GP2

4GB LPDDR4 PoP
Package on Package

| Imaging Processor
"GoPro GP2" processor (M20V)
ARMV8 / CEVA DSP

Micron MT53E512M64D2NZ-46 Code: D8CZK

|
NEW Broadcom BCM4381
via PCIE
|
The Broadcom® BCM4381/BCM4382 system-on-a-chip contains a real-simultaneous dual-band (RSDB) 2 x 2 IEEE 802.11ax (WIFI 6E)-compliant Wireless LAN MAC/Baseband/Radio, IEEE802.15.4 MAC/Baseband/Radio and a single-core Bluetooth 5.3 HCI/LM/LLCP/Baseband/PHY/Radio.

VID:PID 0x14e4:0x4446

|
Sony [Sony](https://www.sony-semicon.com/files/62/pdf/p-13_IMX677-AAPH5-J_Flyer.pdf)
IMX677L [IMX677L](https://www.sony-semicon.com/files/62/pdf/p-13_IMX677-AAPH5-J_Flyer.pdf)
|
Tall sensor 27.5MPixel 1/1.9inch (8.42mm) 8:7 aspect ratio, SLVS Interface

Geometry 5663px x 4949 12-bit
Used 5598px x 4926 10-bit (27.13MP)
Output Video: 5312px x 3984px

|
Bosch
BMI260 IMU [BoschBMI260 IMU](https://www.bosch-sensortec.com/bst/products/all_products/bmi260)
| Accelerometer / Gyro pair 6-axis sensor.

|   NEW TI  <https://www.ti.com/lit/ds/symlink/drv5032.pdf>
DRV5032 [DRV5032](https://www.ti.com/lit/ds/symlink/drv5032.pdf)   |
DRV5032 Ultra-Low-Power Digital-Switch Hall Effect Sensor

Detects North, South, or no magnetism for lens detection.

|
loris_roadrunner
loris_doublewide
loris_macro
| Lens codenames
Anamorphic
MAX 2.5
Macrolens

|  GPS is back
UBlox MAX-M10S  |
u-blox M10 standard precision GNSS modules
Ultra-low-power GNSS receiver

|
Audio
| Stereo Audio

| Qorvo
ACT9150  |  PMIC (Power Management IC) for Socionext.
Power supply, charging, and LED control

|
Qorvo
ACT88760 [QorvoACT88760](https://www.qorvo.com/products/p/ACT88760)
| PMIC #2 0v8 AVS regulator

|  TI <https://www.ti.com/product/TPS62866?utm_source=google&utm_medium=cpc&utm_campaign=app-null-null-GPN_EN-cpc-pf-google-wwe&utm_content=TPS62866&ds_k=TPS62866&DCM=yes&gad_source=1&gclid=CjwKCAjwreW2BhBhEiwAavLwfPb3UlqKC42Iafq7zoKdX8wFVPemdj2pDEKWV2HFlfo5Il4G2JpVNxoCzZ4QAvD_BwE&gclsrc=aw.ds>
TPS62866 [TPS62866](https://www.ti.com/product/TPS62866?utm_source=google&utm_medium=cpc&utm_campaign=app-null-null-GPN_EN-cpc-pf-google-wwe&utm_content=TPS62866&ds_k=TPS62866&DCM=yes&gad_source=1&gclid=CjwKCAjwreW2BhBhEiwAavLwfPb3UlqKC42Iafq7zoKdX8wFVPemdj2pDEKWV2HFlfo5Il4G2JpVNxoCzZ4QAvD_BwE&gclsrc=aw.ds)   | 5.5-V, 6-A synchronous step-down converter with I2C interface

|
Controller

Sitronix
st7701s [Sitronixst7701s](http://www.startek-lcd.com/res/starteklcd/pdres/201705/20170512144242904.pdf)
| Rear LCD (0xC3)
16.7M-color (368px by 552px)
320px by 552px used
Manufacturers: BOE, NVD, Tianma

|
FocalTech
ft3308
| Rear Touch
sensor 368px by 552px

|
Sitronix
st7796h
| Front LCD
320RGB x 480 dot 262K Color
Manufacturers: Tianma or Truly

|
(Part # is unconfirmed)
STM32G081RBI6
[STM32G081RBI6](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962)Security Enclave
"Micronesia 3.0?"
|

- USB-C PD

- Accessory authenticator to ATSHA204

- Battery Authentication

- Reset Handler Monitor

-  RTC - Always "on"

- Encrypted and SIGNED boot & app

- Authenticates BQ Battery sensor

|
(Unconfirmed)

Samsung
KLM8G1GETF-B041 [Samsung KLM8G1GETF-B041](https://www.samsung.com/semiconductor/estorage/emmc/KLM8G1GETF-B041/)
| 8GB eMMC 5.1 HS400 interface

| USB Demuliplexor  | Unknown

|  NEW
GoPro Enduro for GoPro HERO13 Battery  |
Chem-ID 0x4d58
TI Fuel Gauge TI SN27Z562

Manufacturers:
Shenzhen Highpower Technology Co., Ltd. [Shenzhen Highpower Technology Co., Ltd.](https://www.highpowertech.com/)
Dongguan NVT Technology Co., Ltd [Dongguan NVT Technology Co., Ltd](https://www.nvtpower.com/?lang=en)

##
Additional Resources

GoPro HERO12 Teardown [GoPro HERO12 Teardown](https://gethypoxic.com/blogs/technical/gopro-hero12-teardown-gopro-max2-sneak-peak?srsltid=AfmBOorOwtgvD0kzKDiKxlB1bFZIugMjGamUGsUW4LF16QCmtCyLl3mZ)
GoPro HERO11/HERO11 Mini Teardown
[GoPro HERO11/HERO11 Mini Teardown](https://gethypoxic.com/blogs/technical/gopro-hero11-teardown)GoPro Research GitHUB Repo [GoPro Research GitHUB Repo](https://github.com/hypoxic/GoPro-Research)

All we request is you link this article as a source!
Thank you! - Hypoxic Team

LEGAL: This product and/or service is not affiliated with, endorsed by, or in any way associated with GoPro Inc. or its products and services. GoPro, HERO, and their respective logos are trademarks or registered trademarks of GoPro, Inc. HEROBUS and BACPAC are trademarks of GoPro Inc.

### Share this post

Share  [Share](https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown)   Tweet  [Tweet](https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown&text=GoPro HERO13 Black - Review & Teardown)

← Older Post [← Older Post](https://gethypoxic.com/blogs/technical/gopro-hero12-hero11-for-skydiving)   Newer Post → [Newer Post →](https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown)

## Hypoxic Products

All Products › [All Products ›](https://gethypoxic.com/collections)

[IMG: Hypoxic Electronics]

Hypoxic Electronics  [Hypoxic Electronics](https://gethypoxic.com/collections/hypeye-indicators)

[IMG: Camera Switches and Adapters]

Camera Switches and Adapters  [Camera Switches and Adapters](https://gethypoxic.com/collections/camera-switches-and-adapters)

[IMG: Camera Mounts]

Camera Mounts  [Camera Mounts](https://gethypoxic.com/collections/camera-mounts)

[IMG: Custom GoPro Camera Accessories]

Custom GoPro Camera Accessories  [Custom GoPro Camera Accessories](https://gethypoxic.com/collections/custom-gopro-camera-mounts)

[IMG: Ringsights]

Ringsights  [Ringsights](https://gethypoxic.com/collections/ringsights)

[IMG: GoPro Camera Accessories]

GoPro Camera Accessories  [GoPro Camera Accessories](https://gethypoxic.com/collections/gopro)

#### Recent Articles

GoPro Mission 1 PRO: GP3 Image Processing Architecture [GoPro Mission 1 PRO: GP3 Image Processing Architecture](https://gethypoxic.com/blogs/technical/gopro-mission-1-gp3-image-pipeline)
Jun 10, 2026

GoPro MAX 2 - Review & Teardown [GoPro MAX 2 - Review & Teardown](https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown)
Oct 09, 2025

GoPro HERO13 Black - Review & Teardown [GoPro HERO13 Black - Review & Teardown](https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown)
Sep 09, 2024

GoPro HERO12 & HERO11 for Skydiving [GoPro HERO12 & HERO11 for Skydiving](https://gethypoxic.com/blogs/technical/gopro-hero12-hero11-for-skydiving)
Apr 25, 2024

GoPro Waterproof Shutter Remote Investigation [GoPro Waterproof Shutter Remote Investigation](https://gethypoxic.com/blogs/technical/gopro-waterproof-shutter-remote-investigation)
Jan 19, 2024

GoPro HERO12 Teardown & Future Products [GoPro HERO12 Teardown & Future Products](https://gethypoxic.com/blogs/technical/gopro-hero12-teardown-gopro-max2-sneak-peak)
Sep 11, 2023

#### Categories

- a6000 [a6000](https://gethypoxic.com/blogs/technical/tagged/a6000)

- aircraft [aircraft](https://gethypoxic.com/blogs/technical/tagged/aircraft)

- AS-15 [AS-15](https://gethypoxic.com/blogs/technical/tagged/as-15)

- audio [audio](https://gethypoxic.com/blogs/technical/tagged/audio)

- bento4 [bento4](https://gethypoxic.com/blogs/technical/tagged/bento4)

- Boogie Tour [Boogie Tour](https://gethypoxic.com/blogs/technical/tagged/boogie-tour)

- Brick [Brick](https://gethypoxic.com/blogs/technical/tagged/brick)

- camera helmet [camera helmet](https://gethypoxic.com/blogs/technical/tagged/camera-helmet)

- cookie g3 [cookie g3](https://gethypoxic.com/blogs/technical/tagged/cookie-g3)

- disassembly [disassembly](https://gethypoxic.com/blogs/technical/tagged/disassembly)

- factory_reset.txt [factory_reset.txt](https://gethypoxic.com/blogs/technical/tagged/factory_reset-txt)

- gear s3 [gear s3](https://gethypoxic.com/blogs/technical/tagged/gear-s3)

- gopr [gopr](https://gethypoxic.com/blogs/technical/tagged/gopr)

- Gopro [Gopro](https://gethypoxic.com/blogs/technical/tagged/gopro)

- Gopro GP1 [Gopro GP1](https://gethypoxic.com/blogs/technical/tagged/gopro-gp1)

- gopro GP2 [gopro GP2](https://gethypoxic.com/blogs/technical/tagged/gopro-gp2)

- gopro hacker [gopro hacker](https://gethypoxic.com/blogs/technical/tagged/gopro-hacker)

- GoPro HERO4 Wifi [GoPro HERO4 Wifi](https://gethypoxic.com/blogs/technical/tagged/gopro-hero4-wifi)

- gopro hero8 [gopro hero8](https://gethypoxic.com/blogs/technical/tagged/gopro-hero8)

- GoPro HERO9 Leaks [GoPro HERO9 Leaks](https://gethypoxic.com/blogs/technical/tagged/gopro-hero9-leaks)

- GOPRO MAX TEARDOWN [GOPRO MAX TEARDOWN](https://gethypoxic.com/blogs/technical/tagged/gopro-max-teardown)

- GoPro no longer connects to phone [GoPro no longer connects to phone](https://gethypoxic.com/blogs/technical/tagged/gopro-no-longer-connects-to-phone)

- Green Screen [Green Screen](https://gethypoxic.com/blogs/technical/tagged/green-screen)

- Hack [Hack](https://gethypoxic.com/blogs/technical/tagged/hack)

- hacker [hacker](https://gethypoxic.com/blogs/technical/tagged/hacker)

- hacking [hacking](https://gethypoxic.com/blogs/technical/tagged/hacking)

- Hacks [Hacks](https://gethypoxic.com/blogs/technical/tagged/hacks)

- hardware hacking [hardware hacking](https://gethypoxic.com/blogs/technical/tagged/hardware-hacking)

- hdmi [hdmi](https://gethypoxic.com/blogs/technical/tagged/hdmi)

- HERO11 [HERO11](https://gethypoxic.com/blogs/technical/tagged/hero11)

- HERO12 [HERO12](https://gethypoxic.com/blogs/technical/tagged/hero12)

- hero7 [hero7](https://gethypoxic.com/blogs/technical/tagged/hero7)

- HERO9 Leaked [HERO9 Leaked](https://gethypoxic.com/blogs/technical/tagged/hero9-leaked)

- highlight tag [highlight tag](https://gethypoxic.com/blogs/technical/tagged/highlight-tag)

- how to [how to](https://gethypoxic.com/blogs/technical/tagged/how-to)

- hypeye [hypeye](https://gethypoxic.com/blogs/technical/tagged/hypeye)

- hypoxic [hypoxic](https://gethypoxic.com/blogs/technical/tagged/hypoxic)

- ifixit [ifixit](https://gethypoxic.com/blogs/technical/tagged/ifixit)

- KISS [KISS](https://gethypoxic.com/blogs/technical/tagged/kiss)

- linux [linux](https://gethypoxic.com/blogs/technical/tagged/linux)

- Mounts [Mounts](https://gethypoxic.com/blogs/technical/tagged/mounts)

- NEX <https://gethypoxic.com/blogs/technical/tagged/nex>

- phantom x [phantom x](https://gethypoxic.com/blogs/technical/tagged/phantom-x)

- records [records](https://gethypoxic.com/blogs/technical/tagged/records)

- reserve ride [reserve ride](https://gethypoxic.com/blogs/technical/tagged/reserve-ride)

- reverse engineering [reverse engineering](https://gethypoxic.com/blogs/technical/tagged/reverse-engineering)

- Rv <https://gethypoxic.com/blogs/technical/tagged/rv>

- samsung [samsung](https://gethypoxic.com/blogs/technical/tagged/samsung)

- settings [settings](https://gethypoxic.com/blogs/technical/tagged/settings)

- skydive [skydive](https://gethypoxic.com/blogs/technical/tagged/skydive)

- skydiving [skydiving](https://gethypoxic.com/blogs/technical/tagged/skydiving)

- socionext SC2000 [socionext SC2000](https://gethypoxic.com/blogs/technical/tagged/socionext-sc2000)

- Sony [Sony](https://gethypoxic.com/blogs/technical/tagged/sony)

- Still Camera [Still Camera](https://gethypoxic.com/blogs/technical/tagged/still-camera)

- take apart [take apart](https://gethypoxic.com/blogs/technical/tagged/take-apart)

- teardown [teardown](https://gethypoxic.com/blogs/technical/tagged/teardown)

- tizen [tizen](https://gethypoxic.com/blogs/technical/tagged/tizen)

- valkyrie [valkyrie](https://gethypoxic.com/blogs/technical/tagged/valkyrie)

- Videos [Videos](https://gethypoxic.com/blogs/technical/tagged/videos)

- watch [watch](https://gethypoxic.com/blogs/technical/tagged/watch)

- Wifi lost [Wifi lost](https://gethypoxic.com/blogs/technical/tagged/wifi-lost)

- wifi will not turn on [wifi will not turn on](https://gethypoxic.com/blogs/technical/tagged/wifi-will-not-turn-on)

### Quick Links

- Search [Search](https://gethypoxic.com/search)

- About Us [About Us](https://gethypoxic.com/pages/about-us)

- Support [Support](https://gethypoxic.com/pages/hypoxic-and-turnedon-support)

- Where to buy? [Where to buy?](https://gethypoxic.com/pages/dealer-list)

- Terms of Service [Terms of Service](https://gethypoxic.com/pages/terms-and-conditions-of-use-of-website-terms-and-conditions-of-sale-of-products)

- Contact Us [Contact Us](https://gethypoxic.com/pages/contact-us)

- Blog [Blog](https://gethypoxic.com/blogs/technical)

### Get In Touch

Chat is available to the right

Email support@gethypoxic.com

Sorry we do not answer our phone anymore due to non-stop marketers. We are quick to respond with the chat feature to your right

Mail
Get Hypoxic LLC
2211 W. Shannon St.
Chandler, AZ 85224
USA

-    Twitter  [Twitter](https://twitter.com/gethypoxic)

-    Facebook  [Facebook](https://facebook.com/gethypoxic)

-    Google  [Google](https://plus.google.com/115241669246512167014)

-    Instagram  [Instagram](https://instagram.com/gethypoxic)

-    YouTube  [YouTube](http://youtube.com/gethypoxic)

-    Vimeo  [Vimeo](http://vimeo.com/hypoxic)

### Newsletter

-  © 2026 Get Hypoxic LLC

-    amazon pay

-    apple pay

-    diners club

-    discover

-    google pay

-    master

-    paypal

-    shopify pay

-    visa


---
## Links (128)
- https://gethypoxic.com/customer_authentication/redirect?locale=en®ion_country=PH
  - Sign in
- https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE2LCJuYmYiOjE3OTU0OTY1MTZ9.mlOsR1DELqj8VFqTx4qV6DMUXaFi8kzgm3hLAy-C2H4
  - Create an Account
- https://gethypoxic.com/cart
  - Cart 0
- https://gethypoxic.com/
  - Home
- https://gethypoxic.com/products
  - Shop
- https://gethypoxic.com/pages/camera-safety
  - Camera Safety
- https://gethypoxic.com/pages/hypoxic-trunk-photography
  - Photos
- https://gethypoxic.com/pages/hypoxic-services
  - Services
- https://gethypoxic.com/blogs/technical
  - Blog
- https://gethypoxic.com/pages/hypoxic-and-turnedon-support
  - Support
- https://gethypoxic.com/pages/dealer-list
  - Distributors
- https://fccid.io/CNFCPSS1
  - CNF-CPSS1
- https://gopro.com/help/productmanuals
  - GoPro HERO13 User Manual
- https://github.com/hypoxic/GoPro-Research/blob/master/README.md#gopro-camera-database
  - GoPro Camera Database
- https://www.sony-semicon.com/files/62/pdf/p-13_IMX677-AAPH5-J_Flyer.pdf
  - Sony
- https://www.bosch-sensortec.com/bst/products/all_products/bmi260
  - BoschBMI260 IMU
- https://www.ti.com/lit/ds/symlink/drv5032.pdf
  - TI
- https://www.qorvo.com/products/p/ACT88760
  - QorvoACT88760
- https://www.ti.com/product/TPS62866?utm_source=google&utm_medium=cpc&utm_campaign=app-null-null-GPN_EN-cpc-pf-google-wwe&utm_content=TPS62866&ds_k=TPS62866&DCM=yes&gad_source=1&gclid=CjwKCAjwreW2BhBhEiwAavLwfPb3UlqKC42Iafq7zoKdX8wFVPemdj2pDEKWV2HFlfo5Il4G2JpVNxoCzZ4QAvD_BwE&gclsrc=aw.ds
  - TI
- http://www.startek-lcd.com/res/starteklcd/pdres/201705/20170512144242904.pdf
  - Sitronixst7701s
- https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962
  - STM32G081RBI6
- https://www.samsung.com/semiconductor/estorage/emmc/KLM8G1GETF-B041/
  - Samsung KLM8G1GETF-B041
- https://www.highpowertech.com/
  - Shenzhen Highpower Technology Co., Ltd.
- https://www.nvtpower.com/?lang=en
  - Dongguan NVT Technology Co., Ltd
- https://gethypoxic.com/blogs/technical/gopro-hero12-teardown-gopro-max2-sneak-peak?srsltid=AfmBOorOwtgvD0kzKDiKxlB1bFZIugMjGamUGsUW4LF16QCmtCyLl3mZ
  - GoPro HERO12 Teardown
- https://gethypoxic.com/blogs/technical/gopro-hero11-teardown
  - GoPro HERO11/HERO11 Mini Teardown
- https://github.com/hypoxic/GoPro-Research
  - GoPro Research GitHUB Repo
- https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
  - Share
- https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown&text=GoPro HERO13 Black - Review & Teardown
  - Tweet
- https://gethypoxic.com/blogs/technical/gopro-hero12-hero11-for-skydiving
  - ← Older Post
- https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
  - Newer Post →
- https://gethypoxic.com/collections
  - All Products ›
- https://gethypoxic.com/collections/hypeye-indicators
  - Hypoxic Electronics
- https://gethypoxic.com/collections/camera-switches-and-adapters
  - Camera Switches and Adapters
- https://gethypoxic.com/collections/camera-mounts
  - Camera Mounts
- https://gethypoxic.com/collections/custom-gopro-camera-mounts
  - Custom GoPro Camera Accessories
- https://gethypoxic.com/collections/ringsights
  - Ringsights
- https://gethypoxic.com/collections/gopro
  - GoPro Camera Accessories
- https://gethypoxic.com/blogs/technical/gopro-mission-1-gp3-image-pipeline
  - GoPro Mission 1 PRO: GP3 Image Processing Architecture
- https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
  - GoPro HERO13 Black - Review & Teardown
- https://gethypoxic.com/blogs/technical/gopro-waterproof-shutter-remote-investigation
  - GoPro Waterproof Shutter Remote Investigation
- https://gethypoxic.com/blogs/technical/gopro-hero12-teardown-gopro-max2-sneak-peak
  - GoPro HERO12 Teardown & Future Products
- https://gethypoxic.com/blogs/technical/tagged/a6000
  - a6000
- https://gethypoxic.com/blogs/technical/tagged/aircraft
  - aircraft
- https://gethypoxic.com/blogs/technical/tagged/as-15
  - AS-15
- https://gethypoxic.com/blogs/technical/tagged/audio
  - audio
- https://gethypoxic.com/blogs/technical/tagged/bento4
  - bento4
- https://gethypoxic.com/blogs/technical/tagged/boogie-tour
  - Boogie Tour
- https://gethypoxic.com/blogs/technical/tagged/brick
  - Brick
- https://gethypoxic.com/blogs/technical/tagged/camera-helmet
  - camera helmet
- https://gethypoxic.com/blogs/technical/tagged/cookie-g3
  - cookie g3
- https://gethypoxic.com/blogs/technical/tagged/disassembly
  - disassembly
- https://gethypoxic.com/blogs/technical/tagged/factory_reset-txt
  - factory_reset.txt
- https://gethypoxic.com/blogs/technical/tagged/gear-s3
  - gear s3
- https://gethypoxic.com/blogs/technical/tagged/gopr
  - gopr
- https://gethypoxic.com/blogs/technical/tagged/gopro
  - Gopro
- https://gethypoxic.com/blogs/technical/tagged/gopro-gp1
  - Gopro GP1
- https://gethypoxic.com/blogs/technical/tagged/gopro-gp2
  - gopro GP2
- https://gethypoxic.com/blogs/technical/tagged/gopro-hacker
  - gopro hacker
- https://gethypoxic.com/blogs/technical/tagged/gopro-hero4-wifi
  - GoPro HERO4 Wifi
- https://gethypoxic.com/blogs/technical/tagged/gopro-hero8
  - gopro hero8
- https://gethypoxic.com/blogs/technical/tagged/gopro-hero9-leaks
  - GoPro HERO9 Leaks
- https://gethypoxic.com/blogs/technical/tagged/gopro-max-teardown
  - GOPRO MAX TEARDOWN
- https://gethypoxic.com/blogs/technical/tagged/gopro-no-longer-connects-to-phone
  - GoPro no longer connects to phone
- https://gethypoxic.com/blogs/technical/tagged/green-screen
  - Green Screen
- https://gethypoxic.com/blogs/technical/tagged/hack
  - Hack
- https://gethypoxic.com/blogs/technical/tagged/hacker
  - hacker
- https://gethypoxic.com/blogs/technical/tagged/hacking
  - hacking
- https://gethypoxic.com/blogs/technical/tagged/hacks
  - Hacks
- https://gethypoxic.com/blogs/technical/tagged/hardware-hacking
  - hardware hacking
- https://gethypoxic.com/blogs/technical/tagged/hdmi
  - hdmi
- https://gethypoxic.com/blogs/technical/tagged/hero11
  - HERO11
- https://gethypoxic.com/blogs/technical/tagged/hero12
  - HERO12
- https://gethypoxic.com/blogs/technical/tagged/hero7
  - hero7
- https://gethypoxic.com/blogs/technical/tagged/hero9-leaked
  - HERO9 Leaked
- https://gethypoxic.com/blogs/technical/tagged/highlight-tag
  - highlight tag
- https://gethypoxic.com/blogs/technical/tagged/how-to
  - how to
- https://gethypoxic.com/blogs/technical/tagged/hypeye
  - hypeye
- https://gethypoxic.com/blogs/technical/tagged/hypoxic
  - hypoxic
- https://gethypoxic.com/blogs/technical/tagged/ifixit
  - ifixit
- https://gethypoxic.com/blogs/technical/tagged/kiss
  - KISS
- https://gethypoxic.com/blogs/technical/tagged/linux
  - linux
- https://gethypoxic.com/blogs/technical/tagged/mounts
  - Mounts
- https://gethypoxic.com/blogs/technical/tagged/nex
  - NEX
- https://gethypoxic.com/blogs/technical/tagged/phantom-x
  - phantom x
- https://gethypoxic.com/blogs/technical/tagged/records
  - records
- https://gethypoxic.com/blogs/technical/tagged/reserve-ride
  - reserve ride
- https://gethypoxic.com/blogs/technical/tagged/reverse-engineering
  - reverse engineering
- https://gethypoxic.com/blogs/technical/tagged/rv
  - Rv
- https://gethypoxic.com/blogs/technical/tagged/samsung
  - samsung
- https://gethypoxic.com/blogs/technical/tagged/settings
  - settings
- https://gethypoxic.com/blogs/technical/tagged/skydive
  - skydive
- https://gethypoxic.com/blogs/technical/tagged/skydiving
  - skydiving
- https://gethypoxic.com/blogs/technical/tagged/socionext-sc2000
  - socionext SC2000
- https://gethypoxic.com/blogs/technical/tagged/sony
  - Sony
- https://gethypoxic.com/blogs/technical/tagged/still-camera
  - Still Camera
- https://gethypoxic.com/blogs/technical/tagged/take-apart
  - take apart
- https://gethypoxic.com/blogs/technical/tagged/teardown
  - teardown
- https://gethypoxic.com/blogs/technical/tagged/tizen
  - tizen
- https://gethypoxic.com/blogs/technical/tagged/valkyrie
  - valkyrie
- https://gethypoxic.com/blogs/technical/tagged/videos
  - Videos
- https://gethypoxic.com/blogs/technical/tagged/watch
  - watch
- https://gethypoxic.com/blogs/technical/tagged/wifi-lost
  - Wifi lost
- https://gethypoxic.com/blogs/technical/tagged/wifi-will-not-turn-on
  - wifi will not turn on
- https://gethypoxic.com/search
  - Search
- https://gethypoxic.com/pages/about-us
  - About Us
- https://gethypoxic.com/pages/terms-and-conditions-of-use-of-website-terms-and-conditions-of-sale-of-products
  - Terms of Service
- https://gethypoxic.com/pages/contact-us
  - Contact Us
- https://twitter.com/gethypoxic
  - Twitter
- https://facebook.com/gethypoxic
  - Facebook
- https://plus.google.com/115241669246512167014
  - Google
- https://instagram.com/gethypoxic
  - Instagram
- http://youtube.com/gethypoxic
  - YouTube
- http://vimeo.com/hypoxic
  - Vimeo
