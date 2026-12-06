#pragma once
#include "ble_hid_gamepad.h"
#include <string>

std::string ConfigureBleGamepad(const std::string &action, int index);

void InitBleGamepad();
// True only for a complete, recently received/read gamepad report.
bool ReadBleGamepad(walle::GamepadState &state);
