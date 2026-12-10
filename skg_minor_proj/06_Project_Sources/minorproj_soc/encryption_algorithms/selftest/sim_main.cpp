#include "Vibex_minimal_soc.h"
#include "verilated.h"

#include <cstdint>
#include <iostream>
#include <memory>
#include <string>

static constexpr unsigned kBitCycles = 434;
static constexpr uint32_t kBootLimit = 350000000;
static constexpr const char *kModes[] = {
    "ALL", "AES-128-CTR", "SHA-256", "HMAC-SHA-256", "ECDSA P-256",
};
static constexpr unsigned kModeCount = sizeof kModes / sizeof kModes[0];

class SerialReceiver {
 public:
  bool sample(bool tx) {
    bool valid = true;
    if (countdown_ == 0) {
      if (previous_ && !tx) {
        countdown_ = kBitCycles + kBitCycles / 2;
        bit_ = 0;
        value_ = 0;
      }
    } else if (--countdown_ == 0) {
      if (bit_ < 8) {
        value_ |= static_cast<uint8_t>(tx) << bit_++;
        countdown_ = kBitCycles;
      } else {
        valid = tx;
        if (valid) output += static_cast<char>(value_);
      }
    }
    previous_ = tx;
    return valid;
  }

  std::string output;

 private:
  bool previous_ = true;
  unsigned countdown_ = 0;
  unsigned bit_ = 0;
  uint8_t value_ = 0;
};

int main(int argc, char **argv) {
  auto context = std::make_unique<VerilatedContext>();
  context->commandArgs(argc, argv);
  auto dut = std::make_unique<Vibex_minimal_soc>(context.get());
  dut->clk_i = 0;
  dut->rst_ni = 1;
  dut->eval();
  auto tick = [&]() {
    dut->clk_i = 0;
    dut->eval();
    context->timeInc(10);
    dut->clk_i = 1;
    dut->eval();
    context->timeInc(10);
  };

  for (unsigned mode = 0; mode < 8; ++mode) {
    dut->switches_i = mode;
    dut->rst_ni = 0;
    for (unsigned cycle = 0; cycle < 16; ++cycle) tick();
    if (dut->uart_tx_o != 1 || dut->led_o != 0) {
      std::cerr << "FAIL: UART/GPIO reset state\n";
      return 1;
    }
    dut->rst_ni = 1;
    SerialReceiver serial;
    uint32_t cycle = 0;
    for (; cycle < kBootLimit; ++cycle) {
      tick();
      if (!serial.sample(dut->uart_tx_o)) {
        std::cerr << serial.output << "FAIL: UART framing error\n";
        return 1;
      }
      if (dut->led_o == 5 || dut->led_o == 15) break;
    }
    std::cout << serial.output;
    const bool valid = mode < kModeCount;
    const std::string header = std::string("CRYPTO BENCH START\r\nMODE: ") +
                               (valid ? kModes[mode] : "INVALID") + "\r\n";
    const std::string summary = valid ? "CRYPTO BENCH PASSED\r\n" : "CRYPTO BENCH FAILED\r\n";
    const unsigned expected_led = valid ? 5 : 15;
    if (dut->led_o != expected_led || cycle == kBootLimit ||
        serial.output.compare(0, header.size(), header) != 0 ||
        serial.output.size() < summary.size() ||
        serial.output.compare(serial.output.size() - summary.size(), summary.size(), summary) != 0 ||
        (!valid && serial.output.find("TEST ") != std::string::npos)) {
      std::cerr << "FAIL: unexpected UART/LED result in switch mode " << mode
                << " (LEDs " << static_cast<unsigned>(dut->led_o) << ")\n";
      return 1;
    }
    std::cout << "PASS: switch mode " << mode << ", GPIO " << (valid ? "0101" : "1111")
              << " after " << cycle + 1 << " clocks\n";
  }
  dut->final();
  return 0;
}
