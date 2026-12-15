<!-- source: https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
     final:  https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
     fetched: 2026-11-24 08:01:57
     content-type: text/html; charset=utf-8
     bytes: 149132 -->

# GoPro MAX 2 - Teardown – HYPOXIC

GoPro MAX 2 - Teardown – HYPOXIC

[IMG: HYPOXIC]

Photo and Video Accessories for Action Sports  Sign in [Sign in](https://gethypoxic.com/customer_authentication/redirect?locale=en&region_country=PH) or Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE3LCJuYmYiOjE3OTU0OTY1MTd9.N0CVr8BiKJ_EFwjgB7P6re_pmokIvpXDBEOTQGy-HCA)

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

- Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE3LCJuYmYiOjE3OTU0OTY1MTd9.N0CVr8BiKJ_EFwjgB7P6re_pmokIvpXDBEOTQGy-HCA)

Menu

Cart  [Cart](https://gethypoxic.com/cart)

Home [Home](https://gethypoxic.com/) › Technical [Technical](https://gethypoxic.com/blogs/technical) › GoPro MAX 2 - Review & Teardown

# GoPro MAX 2 - Review & Teardown

Posted by Mark Kirschenbaum on Oct 09, 2025

# GoPro MAX 2 "Pebbles"

As in years past, this article is a quick and dirty rundown on the GoPro’s anticipated offering: the GoPro MAX 2.

I don't get paid for these reviews, this is not a physical teardown of a $500 camera but a deep dive at the features and firmware. Luckily, I can gleam much of the hardware from a peak at the firmware and various logs.

Top Level:

- $399.99usd with subscription
$499.99usd full retail

-  64.0W x 69.0H [Same as GoPro MAX]
Depth: 48.7Dmm (Glass lens to lens) [deeper than MAX @ 25mm]
Depth: 26mm (Body) [Same as GoPro MAX]

- Weight: 190g with battery of 32g [MAX was 154g]

- Camera ID: 64 Model: H24.02 Codename: Pebbles

- FCCID: CNF-CPPB1 [CNF-CPPB1](https://device.report/gopro/cppb1) (NEW)

-  GoPro MAX 2 User Manual [GoPro MAX 2 User Manual](https://gopro.com/en/ba/out-of-the-box-experience/max2)

See the extensive teardown of the original GoPro MAX [GoPro MAX](https://gethypoxic.com/blogs/technical/gopro-max-teardown).

[IMG: https://community.gopro.com/servlet/rtaImage?eid=ka0Uv00000059c9&feoid=00NUv0000005NNX&refid=0EMUo00000IqOWw]

## Hardware Changes from GoPro MAX

-  GP2 processor Not GP3! Definitely disappointing and has much to do with the heat this camera produces and battery life.

-  Stacked lenses The biggest surprise was the use of stacked sensors. The designers where able to keep the lenses axial by putting the two CMOS sensors back-to-back on one another. Most manufacturers use a mirror to reflect the image onto a sensor orthogonal to the front plane. GoPro's geometry is likely less expensive to manufacturer and eliminates a complex lossly optical element.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/US20250142192A1-20250501-D00020.png?v=1760046391]

-  New Wifi Chipset via PCIe The MAX 2 uses a similar chipset as the GoPro HERO13, the Broadcom BCM4362. This is a WiFi 6 enabled device (5Ghz band).

-  Battery: New form factor Enduro for MAX 2 battery 1960mAh

-  GPS Still around on the GoPro MAX 2 utilizing the M10.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/US20250142192A1-20250501-D00013.png?v=1760047090]

## Audio

According to GoPro there are 6 total microphones. I believe these are i2s enabled mics that go straight to the audio DSP made by DSP Group. The DMB7 code states five mic input but the DSP can interpolate this to make it appear ambisonic. As far as I can tell without doing a full teardown yet the mics are located 3 on the top, one on the front, and one or possibly two on the rear. The front and rear have weep holes to allow water to drain out.

## Lens

There is an antireflective coating on the glass protection lens. This is not cheap and shows GoPro's commitment to image quality. However, you will see some glow on the stitch line when one side of the camera is sunward and the other is in the shade. UPDATED The lens is an actual optical element. Removing it will distort your image!!!

New lenses are $49.99 so keeping them clean and clear is much cheaper than a new camera.

## Stitching

Because the lenses are axial, the stitching on the GoPro MAX 2 is significantly better than that on the original GoPro MAX. When directly placed on the helmet, you no longer get that horrific fracture of the helmet and mount. Now you will only get a slight line as seen below. I do not find it that distracting and is easily overlooked on videos.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/flywithkatie.png?v=1760114946]Notice the slight line on Katie's MAX2 mount. She is not using an extension at all. Screenshot from FlywithKatie [FlywithKatie](https://www.instagram.com/reel/DPjzsxbEf5P/?utm_source=ig_web_copy_link&igsh=MzRlODBiNWFlZA==) on IG (please follow her)!

To completely remove the line, you would have to raise up the camera. In our sport, it's not worth the risk of an entanglement.

GoPro suggests 14" from the base to completely remove the nadir. I've seen stitching artifacts further than that, so perhaps my camera is not calibrated correctly, or the movement is too quick for the shutter. [IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/canopy.jpg?v=1760055082]
[Stitching or shutter issue on left brake line. Notice all the dust devils there!]

Be advised, you will always see some shading effects in bright light due to the illumination of the replaceable lenses.

## Heat Dissipation & Temperatures

As GoPro was unable to switch to the smaller feature sized processor of the GP3, heat dissipation is a huge concern. Already customers are complaining about runtime of only 20 minutes when the camera is stationary.

To deal with the exorbitant heat of back to back sensors and an aging 12nm processor, GoPro developed some patentable technology. US Patent US20250142192A1 [US Patent US20250142192A1](https://patents.google.com/patent/US20250142192A1/en?oq=US20250142192) illustrates how the external and internal heatsinks are architected.

This is not my area of expertise, but I believe this two heat sink method, allows the GoPro to be used in extreme temperatures without immediately going into thermal shutdown. Environments such as directly in the sun, in the vacuum of space, and in subzero temperatures require special care. The void in the camera's cavity, provides a bit of a thermal buffer zone (think a spring). In most action sports, the camera is physically moving and thus can easily shed the excess heat. This camera is an air-cooled VW Bug, don't keep it stopped and idling too long; it's designed to be moving. Remember, it's an action camera!

For cold environments, I have not seen nor been able to trigger the low temperature, thermal thresholds. GoPro warns about usage below -10C. Keeping batteries on your body and/or the camera on standby, helps in these environments.

Below is the thermal shutdown temperatures for the various components.

|
| DSP  | Sensors   | DMB7
& IMU  | Battery  | PMIC

| Warning
Temp. in C  | 80  | 70  | 90  | 70  | 130

|
Grace
Temp. in C

| 83  | 75  | 95  | 73  | 145

| Mandatory
Temp. in C
| 85  | 78  | 100  | 75  | 148

## Firmware

As a simplification, the GoPro MAX 2 is a GoPro HERO 13 with an additional sensor/lens and a geomagnetic sensor. The user interface is the same with the biggest change being the MAX lens option on the HERO13 is now the Camera Mode: 360 vs Single Lens.

The camera does lack photo timelapse in single lens mode. It can only shoot Timewarp. Additionally, in 360 mode, it can only shoot one photo every 2 second.

## Usage - Skydiving

The GoPro MAX 2 image quality is much better than the GoPro MAX. I feel this is the 360 camera to get this season over the DJI and Insta360 for skydiving. The small formfactor makes it a winner over the X5 and the lens covers makes it more robust than the DJI OSMO360.

As for 360 cameras, they're great for canopy shots, landings, and exits. Additionally, they are awesome for inside the formation provided you are right on top of people.

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/exit.jpg?v=1760055081]

As soon as you get about 8 feet away, the image quality is fairly grainy. These cameras are not a substitution for a primary camera, especially for outside video. If you are going to be part of the action, a 360 camera is a great tool. If you plan on shooting outside video, grab a standard camera. See GetHypoxic Highlights [GetHypoxic Highlights](https://www.instagram.com/s/aGlnaGxpZ2h0OjE4MDY5Mzg1MDcwMjI0ODEx?igsh=MTBqeHhyN3U2bTdwOA==)

[IMG: https://cdn.shopify.com/s/files/1/0727/9841/files/GS012453_RW.jpg?v=1760055081]
[Flying directly on top of them and video appears fairly zoomed-in Video [Video](https://www.instagram.com/s/aGlnaGxpZ2h0OjE4MDY5Mzg1MDcwMjI0ODEx?igsh=MTBqeHhyN3U2bTdwOA==)]

## GoPro Quik

I must say, GoPro Quik does have some nice new features with the object tracking. I tried it out on a 4-way and it worked fairly well provided you break the exit up from the jump. I don't feel it will be super useful for most people who want to flow through a few viewports, but it's definitely a nifty tool.

## Design Wins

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
NEW
Broadcom
BCM4382 via PCIE
|
The Broadcom® BCM4382 system-on-a-chip contains a real-simultaneous dual-band (RSDB) 2 x 2 IEEE 802.11ax (WIFI 6E)-compliant Wireless LAN MAC/Baseband/Radio, IEEE802.15.4 MAC/Baseband/Radio and a single-core Bluetooth 5.3 HCI/LM/LLCP/Baseband/PHY/Radio.

VID:PID 0x14e4:0x4362
(HERO13 uses BCM4381)

|
Sony [Sony](https://www.sony-semicon.com/files/62/pdf/p-13_IMX677-AAPH5-J_Flyer.pdf)
IMX677 [IMX677](https://www.sony-semicon.co.jp/products/common/pdf/IMX677-AAPH5_AAPJ_Flyer.pdf)
|

Diagonal 7.85 mm (Type 1/2.3) CMOS Image Sensor with Square Pixel for Color Cameras. 23.91 M effective Pixels. SLVS interface

|
Bosch
BMI260 IMU [BoschBMI260 IMU](https://www.bosch-sensortec.com/bst/products/all_products/bmi260)
| Accelerometer / Gyro pair 6-axis sensor.

|
NEW
Bosch [Bosch](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmm150-ds001.pdf)
BMM150 [BMM150](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmm150-ds001.pdf)
| BMM150 is a low-power 3-axis geomagnetic sensor.

|
NEW
Chameleon
| Lens codename

|  UBlox  [UBlox](https://www.u-blox.com/en/product/ubx-m10050-chip)
UBLOX M10 [UBLOX M10](https://www.u-blox.com/en/product/ubx-m10050-chip)   |
u-blox M10 standard precision GNSS chip

|
DSP Group
DBMD7 [DSP Group DBMD7](http://ir.dspg.com/news-releases/news-release-details/turnkey-far-field-voice-activation-kit-dsp-group-and-dsp)
|  A high performance advanced voice control and machine learning SoC with custom GoPro Inc. defined AWE Core parameters.

|
BOE LCD [BOE LCD](https://www.boe.com/en/USA)
Sitronix st7796hu (Display)
Sitronix ft3308 (Touch)
| LCD 1.6" x 1" (40mm x 23mm)
Display: 432px by 252px
Used: 432px by 244px
Vendor ID 0xE3 BOE

|

STM32
[STM32](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962)Security Enclave, PMIC

|

- USB-C PD

- Accessory authenticator to ATSHA204

- Battery Authentication

- Reset Handler Monitor

-  RTC - Always "on"

- Encrypted and SIGNED boot & app

- Authenticates BQ Battery sensor

-  NEW CPU & DSP core voltage control

-  NEW GPS, SD, & AVS Power Control

-  NEW Back & Front LED Control

|
(Unconfirmed)

Samsung
KLM8G1GETF-B041 [Samsung KLM8G1GETF-B041](https://www.samsung.com/semiconductor/estorage/emmc/KLM8G1GETF-B041/)
| 8GB eMMC 5.1 HS400 interface

|  NEW
GoPro Enduro for MAX Battery (CPPB1B)
1960mAh
7.63Whr
3.89V
|
Chem-ID 0x4d58
TI Fuel Gauge TI SN27Z562

Manufacturers:
Dongguan NVT Technology Co., Ltd [Dongguan NVT Technology Co., Ltd](https://www.nvtpower.com/?lang=en)
Shenzhen Highpower Technology Co., Ltd. [Shenzhen Highpower Technology Co., Ltd.](https://www.highpowertech.com/)

##
Additional Resources

GoPro MAX 2 Videos on Instagram [GoPro MAX 2 Videos on Instagram](https://www.instagram.com/s/aGlnaGxpZ2h0OjE4MDY5Mzg1MDcwMjI0ODEx?igsh=MTBqeHhyN3U2bTdwOA==)
GoPro MAX Physical Teardown [GoPro MAX Physical Teardown](https://gethypoxic.com/blogs/technical/gopro-max-teardown)
GoPro GP2 Research [GoPro GP2 Research](https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research)
GoPro Camera Database [GoPro Camera Database](https://github.com/hypoxic/GoPro-Research?tab=readme-ov-file#gopro-camera-database) & GitHUB Repo [GitHUB Repo](https://github.com/hypoxic/GoPro-Research)
GoPro HERO13 Teardown [GoPro HERO13 Teardown](https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown)
GoPro HERO11/HERO11 Mini Teardown
[GoPro HERO11/HERO11 Mini Teardown](https://gethypoxic.com/blogs/technical/gopro-hero11-teardown)

All we request is you link this article as a source!
Thank you! - Hypoxic Team

LEGAL: This product and/or service is not affiliated with, endorsed by, or in any way associated with GoPro Inc. or its products and services. GoPro, HERO, and their respective logos are trademarks or registered trademarks of GoPro, Inc. HEROBUS and BACPAC are trademarks of GoPro Inc.

### Share this post

Share  [Share](https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown)   Tweet  [Tweet](https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown&text=GoPro MAX 2 - Review & Teardown)

← Older Post [← Older Post](https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown)   Newer Post → [Newer Post →](https://gethypoxic.com/blogs/technical/gopro-mission-1-gp3-image-pipeline)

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
## Links (135)
- https://gethypoxic.com/customer_authentication/redirect?locale=en®ion_country=PH
  - Sign in
- https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAxMzE3LCJuYmYiOjE3OTU0OTY1MTd9.N0CVr8BiKJ_EFwjgB7P6re_pmokIvpXDBEOTQGy-HCA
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
- https://device.report/gopro/cppb1
  - CNF-CPPB1
- https://gopro.com/en/ba/out-of-the-box-experience/max2
  - GoPro MAX 2 User Manual
- https://gethypoxic.com/blogs/technical/gopro-max-teardown
  - GoPro MAX
- https://www.instagram.com/reel/DPjzsxbEf5P/?utm_source=ig_web_copy_link&igsh=MzRlODBiNWFlZA==
  - FlywithKatie
- https://patents.google.com/patent/US20250142192A1/en?oq=US20250142192
  - US Patent US20250142192A1
- https://www.instagram.com/s/aGlnaGxpZ2h0OjE4MDY5Mzg1MDcwMjI0ODEx?igsh=MTBqeHhyN3U2bTdwOA==
  - GetHypoxic Highlights
- https://www.sony-semicon.com/files/62/pdf/p-13_IMX677-AAPH5-J_Flyer.pdf
  - Sony
- https://www.sony-semicon.co.jp/products/common/pdf/IMX677-AAPH5_AAPJ_Flyer.pdf
  - IMX677
- https://www.bosch-sensortec.com/bst/products/all_products/bmi260
  - BoschBMI260 IMU
- https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmm150-ds001.pdf
  - Bosch
- https://www.u-blox.com/en/product/ubx-m10050-chip
  - UBlox
- http://ir.dspg.com/news-releases/news-release-details/turnkey-far-field-voice-activation-kit-dsp-group-and-dsp
  - DSP Group DBMD7
- https://www.boe.com/en/USA
  - BOE LCD
- https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962
  - STM32
- https://www.samsung.com/semiconductor/estorage/emmc/KLM8G1GETF-B041/
  - Samsung KLM8G1GETF-B041
- https://www.nvtpower.com/?lang=en
  - Dongguan NVT Technology Co., Ltd
- https://www.highpowertech.com/
  - Shenzhen Highpower Technology Co., Ltd.
- https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
  - GoPro GP2 Research
- https://github.com/hypoxic/GoPro-Research?tab=readme-ov-file#gopro-camera-database
  - GoPro Camera Database
- https://github.com/hypoxic/GoPro-Research
  - GitHUB Repo
- https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
  - GoPro HERO13 Teardown
- https://gethypoxic.com/blogs/technical/gopro-hero11-teardown
  - GoPro HERO11/HERO11 Mini Teardown
- https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
  - Share
- https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown&text=GoPro MAX 2 - Review & Teardown
  - Tweet
- https://gethypoxic.com/blogs/technical/gopro-mission-1-gp3-image-pipeline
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
- https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
  - GoPro MAX 2 - Review & Teardown
- https://gethypoxic.com/blogs/technical/gopro-hero12-hero11-for-skydiving
  - GoPro HERO12 & HERO11 for Skydiving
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
