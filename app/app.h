/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8's half of the contract with fm1-base (device/unity.c, host/plat_host.c) */
#pragma once
#include <stdint.h>
#define APP_GAIN(m) (((m) * (m) >> 12) * (m) >> 12)    /* MASTER's law: the cube, 18 dB down in the middle; the square was loud all the way */
#include "plat.h"
#define APP_NAME "NEXT-8"
#ifndef APP_VERSION
#define APP_VERSION "0.1.2"
#endif
#define APP_SPLASH
#define APP_BLOCK 128u
#define APP_TOUCH
#define APP_CANVAS_PX (240u * 100u)
#define APP_SYSEX_BYTE
#define APP_SYSEX
int app_sysex(const uint8_t *p, uint32_t n);
#define APP_USB_CAPTURE
const int32_t *app_usb_capture(const int32_t *lr, uint32_t n);
enum { OBJ_SETTINGS, OBJ_PANEL, OBJ_NOBJ };
#define APP_STORE_MAP {0xFC000u, 0xE5000u}                      /* the settings, sets and songs; the calibration */
/* the user patterns, a sector each */
#define NUSER 21u
#define USER_AT(s) (0xE7000u + (s) * 4096u)
void app_init(void);
void app_render(int32_t *lr, uint32_t n, uint32_t master_q12);
void app_panic(void);
void app_ui_init(void);
void app_splash(void);
void app_frame(void);
void app_input_only(void);
void app_say(const char *a, const char *b);
void app_sysex_byte(uint8_t b);
#define APP_HOST_EXPECT
int app_expect(const char *what, int *got);
