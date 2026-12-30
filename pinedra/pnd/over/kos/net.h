#pragma once
#include <stdint.h>
uint16_t net_crc16ccitt(const uint8_t *data, int size, uint16_t start);
