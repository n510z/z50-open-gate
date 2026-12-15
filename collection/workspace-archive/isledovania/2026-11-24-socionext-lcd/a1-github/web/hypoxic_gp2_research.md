<!-- source: https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
     final:  https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
     fetched: 2026-11-24 07:52:10
     content-type: text/html; charset=utf-8
     bytes: 168564 -->

# Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini – HYPOXIC

Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini – HYPOXIC

[IMG: HYPOXIC]

Photo and Video Accessories for Action Sports  Sign in [Sign in](https://gethypoxic.com/customer_authentication/redirect?locale=en&region_country=PH) or Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAwNzMwLCJuYmYiOjE3OTU0OTU5MzB9.u9ATzODSnpoy8EZw0i5t8aPV-qlFxfMcmU-Xrpb2JEQ)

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

- Create an Account [Create an Account](https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAwNzMwLCJuYmYiOjE3OTU0OTU5MzB9.u9ATzODSnpoy8EZw0i5t8aPV-qlFxfMcmU-Xrpb2JEQ)

Menu

Cart  [Cart](https://gethypoxic.com/cart)

Home [Home](https://gethypoxic.com/) › Technical [Technical](https://gethypoxic.com/blogs/technical) › Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini

# Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini

Posted by Mark Kirschenbaum on Dec 10, 2022

Although my research is not complete, I've ascertained enough details about the Socionext/GoPro GP2 that it's time to release my notes. Below is my working journal as I study an unknown, undocumented processor. There are definitely some big changes from the GoPro GP1 processor, but the codebase remains roughly the same.

I suggest reading the GoPro GP1 Research [GoPro GP1 Research](https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study) before continuing on as this blog builds upon that device. Also, be sure to read the teardowns of the GoPro HERO11/Mini [GoPro HERO11/Mini](https://gethypoxic.com/blogs/technical/gopro-hero11-teardown%20) and the GoPro HERO10 [GoPro HERO10](https://gethypoxic.com/blogs/technical/gopro-hero10-teardown).

## Specifications

- Codename: Socionext Milbeaut m20v

- Quad aarch64 Cortex-A53 up to 800Mhz, 1Ghz overdrive

- Micron 4GB LPDDR Package on Package

- Linux on one core, RTOS t-Kernel on the other three

- Integrated CEVA-XM6 [CEVA-XM6](https://www.ceva-dsp.com/product/ceva-xm6/) DSP Core

- L1 I-Cache: 64 KBytes

- L1 D-Cache: 32 KBytes

- L2 D-Cache: 1024 KBytes

- TSMC 12FFC process FinFET* <https://www.techinsights.com/products/dfr-2202-803>

## Scoring Serial

One of my first steps, after getting the watertight-sealed GoPro split, was finding the serial Tx and Rx pins. The GoPro has two operating systems running concurrently, an T-Kernel RTOS and Linux. Each of these have dedicated uarts for console access. My general methodology is to reset the device under test (DUT) and probe test pads with my oscilloscope. I'm looking for the bootup console splash sequence.

I've found these DSD Tech 1V8 FTDI adapters [DSD Tech 1V8 FTDI adapters](https://amzn.to/3iRs4ru) from Amazon work well on windows and linux boxes, additionally, they're super inexpensive. Additionally, Joe Fitz's Tigard  [Tigard](https://www.crowdsupply.com/people/securelyfitz)is an awesome multitool for those using Linux and iOS operating systems.

[IMG: GoPro HERO11 Mini GP2]

Resetting the GoPro HERO11 Mini inside the case while probing became difficult without easy access to the mode button. Therefore, I located the mode button test pad to power up the board before each test pad probe hit. In the end, I found it best to tear apart the whole GoPro and have it connected on my desk.

## Power

With it torn apart, I added a VUSB+ input vs. the battery and continued probing for the UARTs. Here are the located power sources.

VBATT ~4.4v

[IMG: GoPro HERO11 Mini Battery pin]

VUSB (5volt)

[IMG: GoPro HERO11 Mini VBUS]

## ...and Serial

The 1.8volt Linux console out (Tx) was easily found and the assumption was made Linux In (Rx) laid nearby. This pin was located and noted that it was tied to a 10K pullup. From that we could locate the RTOS Rx and figured the alignment was the same as linux. GoPro turns off the console for the RTOS but it will echo your commands when found. Issuing:

```
t dbg on
```

will turn on the debug messages.

[IMG: GoPro HERO11 teardown]

## Teardown Timelapse

This is my process opening the GoPro HERO11 Mini and finding the serial pins. Slow it down if you are interested in various parts.

## GoPro HERO11 Mini for Drones, Naked, de-cased Version

Many people come to us for help getting their GoPro's working for drone and cinewhoop applications. Below are the test pads for the shutter and mode switches. Additionally, you will need to add VBUS+ at 5v and VBatt for the GoPro HERO11 Black Mini to operate without a battery. All the mounting holes are ground.
Excuse our additional wires as they are for the GP2 debugging.

NOTE: These shutter and mode test pads have a diode for protection. None-the-less, the input should be open drain. In other words from high-z to ground.

[IMG: Hypoxic's GoPro HERO11 Mini - Shutter & Mode Pinouts]

## Standalone Power

USE CAUTION!
NOT RESPONSIBLE FOR BURNING OUT YOUR CAMERA.
NO REVERSE POLARITY PROTECTION!
There are a few ways to power on the GoPro HERO11 Mini without a battery pack. One of the ways is to directly connect VUSB to VBATT. Although VBATT max is around 4.4v the switcher seems to handle the over voltage just fine. If you're worried, just add a standard diode from VUSB to VBATT to drop the voltage.

Method 1:
Below is the modification I made. Notice how the red wire bridges the tall capacitor on VUSB and pin 5 of the switch for VBATT+. Please ignore my other wires used for testing. The small 0204 capacitor is not tied to the big 0603 cap, but it appears so in the image due to lack of depth.

Then use either VUSB or VBATT+ test pads to +5v to power.

METHOD 2:
Connect the VBATT+ pads and VUSB to your +5V power source. Their location is shown in the above Power section.

Again, be careful and protect against over voltages. In other words, use a regulated power source.

Max current consumption is over 1.2AMPS!

IMPORTANT! You will need your battery to update the GoPro in the future.

Use this at your own risk! Hypoxic and Trunk are not liable for damages this causes!!!!

[IMG: GoPro HERO11 Mini Self Power Hack by Hypoxic]

## PLEASE READ WARNINGS ABOVE! USE WITH CAUTION

##
JTAG-IN'

As I wanted complete control of the GP2, I decided to locate the JTAG pins. Using Joe Grand's [Joe Grand's](https://twitter.com/joegrand) JTAGULATOR [JTAGULATOR](http://www.grandideastudio.com/jtagulator/) and deducing I need six contiguous pins, I was able to quickly assign the functionality.

Then using Joe Fitz's [Joe Fitz's](https://twitter.com/securelyfitz) Tigard [Tigard](https://www.crowdsupply.com/people/securelyfitz), I begun creating an OpenOCD configuration file. The resulting file can be found here [here](https://cdn.shopify.com/s/files/1/0727/9841/files/tigard-jtag-gp2.cfg?v=1670731988) but it is very preliminary.

Please note, that the supervisor will reset the GP2 if the heartbeat is not given by the GP2 within a timeframe. To disable this watchdog, you must send the following to the RTOS via serial.

```
t frw mcu heartbeat 0
```

## Development Connector Pinout

The below pin out numbering scheme is my own. Most likely their numbering scheme toggles between the two rows.

[IMG: GoPro Development Connector Pinout by Hypoxic]

CAUTION: 1.8 volt serial and jtag signals required!

|  Pin  | Use  | Pin  | Use

| 1  | Moorea SWD   | 16  | 4 volt sense

| 2  | Moorea SWD  | 17  | x Not Inspected
(float)

| 3  | nMode Button
No diode must be 1.8v   | 18  | x Not Inspected

| 4  | JTAG TCLK  | 19  | nShutter Button
No diode must be 1.8v

| 5  | JTAG TDO  | 20  | Linux serial Out

| 6  | JTAG TDI  | 21  | Linux serial In

| 7  | JTAG TMS  | 22  | RTOS serial Out

| 8  | JTAG TRST  | 23  | RTOS serial In

| 9  | JTAG SRST  | 24  | x Not Inspected

| 10  | GND  | 25  | GND

| 11  | x Not Inspected   | 26  | x Not Inspected

| 12  | x Not Inspected   | 27  | x Not Inspected

| 13  | x Not Inspected   | 28  | x Not Inspected

| 14  | x Not Inspected   | 29  | GND

| 15  | 1V8 (target VDD)  | 30  | x Not Inspected

Since I plan on having this GoPro as my GP2 development hardware, I ended up building a platform for the debug pins. I've found this more reliable than constantly second guessing if a pin broke off or shorted the hardware.

Care must be taken as there is no heat sink and running at 100% CPU can put it into thermal shutdown quickly!

## [IMG: GoPro HERO11 Mini Research]

## Security Enclave "Moorea"

Similar to all GoPro's since, and including, the GoPro HERO5, the GoPro HERO11 has an external supervisor microcontroller. Updated on the GoPro HERO11 & Mini, the supervisor now resides in a STMicro STM32G08 [STM32G08](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962) part. It is named Moorea.

Functionality:

- USB-C PD controller via FUSB302

- Multiplexor controller for the various accessories over USB-C (audio, Slimbus, i2c)

- ATSHA204 validator for genuine GoPro Accessories

- TI BQ battery authenticator and health interface

- Watchdog / heartbeat

- Unique identifier housing

- RTC and wakeup clock with backup battery

Updating

Updates of Moorea are signed and encrypted. Decryption key is not yet known but SCA on STMicro devices have worked in the past. A development kit is on order.

## Firmware Updates

New to the GP2,are signed firmware updates. The bootstrap up to the Linux & RTOS operating systems are signed. Interesting to note is the bootstrap (EL3 supervisor code) uses a different key than the rest of the firmware.

This key, along with the signature type, is programmed in OTP e-fuses.

Below is what we know about the functionality, loading addresses, and signature of the various partitions.

|

eMMC
Part.
| Type  | Function  | Sign  | Loading
Address

| bootrom  | -  | verifies and calls
bootstrap  | rom  | 08100000

| Boot  | 0  |
HERO11

EL3 Code
bootstrap loader
FW programmer
| Yes
Key0  | 08200000

| Boot  | 0  |
HERO13

Bootstrap1 - Loads Bootstrap2
| Yes
Key0  | 08200000

| 15  | 3  |
HERO13

Bootstrap2 - Loads Section3 (EL3 Code)
| Yes
Key1  | 18003000

| 3  | 3  |
HERO13

EL3 Code
FW programmer
Loads MEM0, Linux, DTB, RTOS
|  Yes
Key1   | 40000000

| -  |   | eMMC Partition Tables
[0x000:0x0800] Primary
[0x800:0x1000] Secondary  | -  |

| 0  | 0  | DDR Config[not in update]
DDRCONFIG: 0x1000
ACSM:0x11000

DSP Code
IMEM(u16): 0x12C00->5000
DMEM0:0x18C00->58000
DMEM1:0x20C00->5C000  | No  | 0x5000

| 2  | -  | Calibration  | -  | -

| 4  | 1  | RTOS  | Yes
Key1  | 40200000

| 5  |   |   |   |

| 7  | 2  | Linux  |
Yes
Key1

Not checked
| 50080000

| 8  | 3  | RootFS  |
Yes
Key1

Not checked
| 45400000

| 9  | 2  | Device Tree (dtb)  |
Yes
Key1

Not checked
| 50000000

| 10  | -  | Preferences  | -  | -

| 12  | -  | Vendor  | -  | -

## Mounts / Drives

As with the GP1, there are 4 FAT16 "drives" proceeding the standard eMMC tables. Two 512MB, two 1GB.

## Signatures

GoPro Inc. uses NIST256p ECDSA to sign the various sections. The bootrom reads the loader's public key from an internal e-fuse. For the rest of the firmware partitions, the signature is hard coded within the bootstrap.

The SHA256 hash and signature is validated before programming the various partitions. The bootstrap code is the only code whose signature is verified before running.

For completeness the public keys are provided below:

#### HERO11Mini

```
Public Key 0 - Bootstrap (e-Fuse):
0410acc22d955ee99c892ff2d8c425feba15535505c13a1ac41abe54e9e991f05ee2d3c49af00ca60cf511f831242d28b69a7b744531fa02538dd6ae2ef1f2deb6

HERO11Mini - User Space
Public Key 1 - User Space (Bootstrap):
0441a5d7de256fab0bee9989283fa7cdaacdbe748cf80014f473d5cb4c0851d89ed139dd43b3ba99144d16cb9716285620c0a61deef7a9afff2aaf124d21b158f5
(Raw)
0xDE 0xD7 0xA5 0x41 0x0B 0xAB 0x6F 0x25
0x28 0x89 0x99 0xEE 0xAA 0xCD 0xA7 0x3F
0x8C 0x74 0xBE 0xCD 0xF4 0x14 0x00 0xF8
0x4C 0xCB 0xD5 0x73 0x9E 0xD8 0x51 0x08
0x43 0xDD 0x39 0xD1 0x14 0x99 0xBA 0xB3
0x97 0xCB 0x16 0x4D 0x20 0x56 0x28 0x16
0xEE 0x1D 0xA6 0xC0 0xFF 0xAF 0xA9 0xF7
0x4D 0x12 0xAF 0x2A 0xF5 0x58 0xB1 0x21
```

HERO12
Userspace

```
(RAW)
0x91 0x8A 0xC7 0xBB 0xD7 0xDA 0xFB 0x77
0x0C 0x57 0x9E 0x1B 0x6B 0x1A 0x60 0xDE
0xFD 0xF9 0xD8 0x7D 0x65 0x62 0xA1 0x52
0x8B 0x05 0x76 0xC4 0x90 0x99 0x85 0x60
0x46 0x93 0xBF 0xE2 0xC7 0x4F 0x64 0xC4
0x9D 0x07 0x1D 0x30 0x51 0xBD 0x3B 0x28
0x23 0x9B 0x8A 0x17 0x14 0x40 0x61 0x22
0x8B 0xE8 0xA8 0x9F 0x74 0xA1 0x95 0xE5

```

HERO13
Userspace

```
(RAW)
0x14 0x66 0x73 0xF6 0xDC 0x8D 0x77 0x80
0xD7 0xFE 0x55 0x8B 0x4A 0x68 0xEE 0x39
0x1C 0xB3 0x56 0x33 0xA7 0x86 0xED 0x39
0x4D 0x28 0x45 0x45 0xFD 0x97 0xB8 0x3E
0x42 0x5C 0xBB 0x07 0x29 0xBB 0x7C 0x5E
0x33 0x62 0x2C 0xB8 0x15 0x7F 0xA1 0x5B
0x4E 0xC4 0x7F 0xDD 0xC3 0xAF 0x2B 0x03
0x09 0x36 0x90 0xA4 0x68 0xF5 0xAE 0xF9
```

### EFuses
HERO12

```
(DWORD)
00000201 47eb88c9 70712fe7 f580e29b 5d78da33 702419dd 5766a95b a8cd732b b5d28f3e 8a602908 3d5be81c 78a3e4fd e8855e64 142f67eb 2c20445f 0c47858b 71364613 
```

HERO13

```
(RAW)
0x01 0x02 0x00 0x00
0xA3 0x31 0x01 0x37 0xBB 0x9F 0x41 0x04
0x6D 0xF8 0xA7 0x78 0x08 0x08 0x18 0x68
0x20 0x3E 0xFF 0x4B 0xB9 0xB6 0x35 0xA3
0x6A 0xAE 0x2C 0xD2 0x2B 0x14 0x77 0xCA
0xEE 0xA2 0x98 0x4D 0x08 0x38 0x47 0x05
0x64 0x57 0xCB 0xDF 0x14 0xF0 0xBA 0xDB
0x36 0x16 0x00 0x67 0x96 0xBB 0xCC 0x02
0xD7 0x45 0x23 0x3E 0x07 0x75 0xEE 0x09
```

### BootROM

Unfortunately, the bootROM now requires a signed SD.DAT or USB supplied image to run EL3 security level code. Therefore, a third party recovery tool may not be possible if the camera is bricked.

## Signature Header

In addition to the MILBEAUT header, signed sections also contain the following data. The public key is missing from key 1 sections.

Notice, just the signatures and hash in this table are big endian so native ARM loads need to byte swap the uint32.

Offsets given below are without the MILBEAUT partition header of 0x10 length.
[b'MILBEAUT'] [u16:type] [u16:partition] [u32:length in bytes]

| Offset  | Byte len  | Purpose

| 0  | 4  | 'GPRO' Magic Key

| 4  | 0x20  |  ecdsa _r point

| 0x24  | 0x20  | ecdsa_s point

| 0x44  | 0x20  | sha256 hash

| 0x64  | 0x40  | raw public key
(no DER identifier)

| 0xA4  | 0x20  | sha256 post vector

| --  | --  | --

| 0xB4  |   | sha256 calculation
start

| 0xB4  | 4  | always '1'

| 0xB8  | 4  | header len?

| 0xBC  | 4  |
data length
(without header)

| 0xC0  | 4  |
always '1' -
Assuming signing enabled

| 0xC4  | 4  |
Signing type [ignored]
0 - Off
2 - ecdsa p256
4 - hash verification

| 0xC8  | 0x10  |
Possible iv or nonce

| 0x200  | -  |
Start of data

## SHA256

The SHA256 calculations starts at header offset 0xB4 and continues through the data. It then adds the "sha256 post vector" 0x10 bytes in an attempt to obfuscate the sha256 calculation.

## Conclusion

More work is still to be done, but I'm happy with my understanding of this processor and it's security. All I ask is you please link this document if you use this information for your own endeavors. This is weeks of work I'm providing for free.

Research is ongoing. Please checkback soon!

Thank you
-Trunk

LEGAL: This product and/or service is not affiliated with, endorsed by, or in any way associated with GoPro Inc. or its products and services. GoPro, HERO, and their respective logos are trademarks or registered trademarks of GoPro, Inc. HEROBUS and BACPAC are trademarks of GoPro Inc.

* Process information from Tech Insights
https://www.techinsights.com/products/dfr-2202-803 [https://www.techinsights.com/products/dfr-2202-803](https://www.techinsights.com/products/dfr-2202-803)

### Share this post

Share  [Share](https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research)   Tweet  [Tweet](https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research&text=Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini)

-  Tags: gopro GP2 [gopro GP2](https://gethypoxic.com/blogs/technical/tagged/gopro-gp2), gopro hacker [gopro hacker](https://gethypoxic.com/blogs/technical/tagged/gopro-hacker), teardown [teardown](https://gethypoxic.com/blogs/technical/tagged/teardown)

← Older Post [← Older Post](https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study)   Newer Post → [Newer Post →](https://gethypoxic.com/blogs/technical/filming-skydiving-bigways)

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
## Links (125)
- https://gethypoxic.com/customer_authentication/redirect?locale=en®ion_country=PH
  - Sign in
- https://shopify.com/7279841/account?locale=en®ion_country=PH&buyer_flags=eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJoeXBveGljLTIubXlzaG9waWZ5LmNvbSIsImZsYWdzIjpbXSwiZXhwIjoxNzk2MTAwNzMwLCJuYmYiOjE3OTU0OTU5MzB9.u9ATzODSnpoy8EZw0i5t8aPV-qlFxfMcmU-Xrpb2JEQ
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
- https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study
  - GoPro GP1 Research
- https://gethypoxic.com/blogs/technical/gopro-hero11-teardown%20
  - GoPro HERO11/Mini
- https://gethypoxic.com/blogs/technical/gopro-hero10-teardown
  - GoPro HERO10
- https://www.ceva-dsp.com/product/ceva-xm6/
  - CEVA-XM6
- https://www.techinsights.com/products/dfr-2202-803
  - *
- https://amzn.to/3iRs4ru
  - DSD Tech 1V8 FTDI adapters
- https://www.crowdsupply.com/people/securelyfitz
  - Tigard
- https://twitter.com/joegrand
  - Joe Grand's
- http://www.grandideastudio.com/jtagulator/
  - JTAGULATOR
- https://twitter.com/securelyfitz
  - Joe Fitz's
- https://cdn.shopify.com/s/files/1/0727/9841/files/tigard-jtag-gp2.cfg?v=1670731988
  - here
- https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G081RBI6/11590962
  - STM32G08
- https://www.facebook.com/sharer.php?u=https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
  - Share
- https://twitter.com/share?url=https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research&text=Socionext GoPro GP2 Research on the GoPro HERO11 Black Mini
  - Tweet
- https://gethypoxic.com/blogs/technical/tagged/gopro-gp2
  - gopro GP2
- https://gethypoxic.com/blogs/technical/tagged/gopro-hacker
  - gopro hacker
- https://gethypoxic.com/blogs/technical/tagged/teardown
  - teardown
- https://gethypoxic.com/blogs/technical/filming-skydiving-bigways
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
- https://gethypoxic.com/blogs/technical/gopro-max-2-review-teardown
  - GoPro MAX 2 - Review & Teardown
- https://gethypoxic.com/blogs/technical/gopro-hero13-black-teardown
  - GoPro HERO13 Black - Review & Teardown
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
