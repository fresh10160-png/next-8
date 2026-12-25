/* SPDX-License-Identifier: MPL-2.0 */
/* the few string functions used, without a C library: the FM-1's build has memcpy, memset and memcmp of its own */
#pragma once
#include <stdint.h>
#ifdef PLAT_HOST
#include <string.h>
#else
void *memcpy(void *, const void *, unsigned int);
void *memset(void *, int, unsigned int);
int memcmp(const void *, const void *, unsigned int);
static inline int strcmp_(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return (uint8_t)*a - (uint8_t)*b; }
static inline void strcpy_(char *d, const char *s) { while ((*d++ = *s++) != 0) { } }
#define strcmp strcmp_
#define strcpy strcpy_
#endif
