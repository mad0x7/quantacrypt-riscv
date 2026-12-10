#include "Vsecure_sim_top.h"
#include "verilated.h"
#include "verilated_fst_c.h"

#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

class SerialReceiver {
 public:
  void sample(bool tx) {
    if (!receiving_) {
      if (previous_ && !tx) {
        receiving_ = true;
        countdown_ = kBitCycles + kBitCycles / 2;
        bit_ = value_ = 0;
      }
    } else if (--countdown_ == 0) {
      if (bit_ < 8) {
        value_ |= static_cast<uint8_t>(tx) << bit_++;
        countdown_ = kBitCycles;
      } else {
        if (!tx) throw std::runtime_error("UART stop-bit error");
        const auto byte = static_cast<char>(value_);
        if (byte == '\n' && previous_byte_ != '\r') {
          throw std::runtime_error("UART line missing carriage return");
        }
        if (byte != '\r') output += byte;
        previous_byte_ = byte;
        receiving_ = false;
      }
    }
    previous_ = tx;
  }

  std::string output;

 private:
  static constexpr unsigned kBitCycles = 217;
  bool previous_ = true, receiving_ = false;
  char previous_byte_ = '\0';
  unsigned countdown_ = 0, bit_ = 0, value_ = 0;
};

class Flash {
 public:
  void load(const char *name) {
    std::ifstream file(name, std::ios::binary);
    if (!file) throw std::runtime_error(std::string("Cannot open flash fixture ") + name);
    bytes_.assign(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>());
  }

  uint32_t manifest_word(size_t offset) const {
    uint32_t word = 0;
    for (unsigned byte = 0; byte < 4; ++byte) {
      word |= static_cast<uint32_t>(bytes_.at(offset + byte)) << (8 * byte);
    }
    return word;
  }

  void sample(Vsecure_sim_top &dut) {
    const bool clock = dut.spi_sck_o;
    if (dut.spi_cs_no) {
      command_ = bit_ = 0;
      dut.spi_miso_i = 1;
    } else if (!clock_ && clock) {
      if (bit_ < 32) command_ = (command_ << 1) | dut.spi_mosi_o;
      ++bit_;
    } else if (clock_ && !clock && bit_ >= 32 && bit_ < 64) {
      if ((command_ >> 24) != 3) throw std::runtime_error("Unexpected SPI opcode");
      const uint32_t offset = (command_ & 0xffffff) + (bit_ - 32) / 8 - 0x800000;
      const uint8_t byte = offset < bytes_.size() ? bytes_[offset] : 0xff;
      dut.spi_miso_i = (byte >> (7 - (bit_ - 32) % 8)) & 1;
    }
    clock_ = clock;
  }

 private:
  std::vector<uint8_t> bytes_;
  bool clock_ = false;
  uint32_t command_ = 0, bit_ = 0;
};

int main(int argc, char **argv) {
  if (argc < 3 || argc % 2 != 1) {
    std::cerr << "Usage: Vsecure_sim_top FILE EXPECTED [FILE EXPECTED...]\n";
    return 1;
  }
  VerilatedContext context;
  context.commandArgs(argc, argv);
  const bool wave = std::getenv("WAVE") != nullptr;
  context.traceEverOn(wave);
  Vsecure_sim_top dut(&context);
  dut.rst_ni = 1;
  dut.clk_i = 0;
  dut.eval();
  VerilatedFstC trace;
  if (wave) {
    dut.trace(&trace, 3);
    trace.open("secure.fst");
  }
  Flash flash;
  auto tick = [&]() {
    dut.clk_i = 0;
    dut.eval();
    if (trace.isOpen()) trace.dump(context.time());
    context.timeInc(20);
    dut.clk_i = 1;
    dut.eval();
    flash.sample(dut);
    if (trace.isOpen()) trace.dump(context.time());
    context.timeInc(20);
  };
  try {
    for (int test = 1; test < argc; test += 2) {
      dut.rst_ni = 0;
      for (unsigned cycle = 0; cycle < 16; ++cycle) tick();
      if (dut.boot_unlocked_o || dut.led_o || !dut.spi_cs_no) {
        throw std::runtime_error("Reset did not relock boot or reset outputs");
      }
      flash.load(argv[test]);
      const std::string expected = argv[test + 1];
      const bool valid = expected == "PASS";
      std::cout << "CASE " << argv[test] << " expected " << expected << '\n' << std::flush;
      SerialReceiver serial;
      size_t printed = 0;
      bool finished = false;
      dut.rst_ni = 1;
      for (uint64_t cycle = 1; cycle <= 300000000; ++cycle) {
        tick();
        serial.sample(dut.uart_tx_o);
        if (serial.output.size() > printed && serial.output.back() == '\n') {
          std::cout << serial.output.substr(printed) << std::flush;
          printed = serial.output.size();
        }
        if (!valid && dut.boot_unlocked_o) throw std::runtime_error("Rejected boot unlocked execution");
        if (dut.led_o == 2 || dut.led_o == 15) {
          const auto has = [&](const std::string &line) {
            return serial.output.find(line + '\n') != std::string::npos;
          };
          std::string rejection = "REJECT " + expected + '\n';
          if (expected == "DIGEST") rejection = "Manipulated firmware rejected\n";
          if (expected == "ROLLBACK") rejection = "ROLLBACK detected. Firmware rejected\n";
          const bool rejected = serial.output.size() >= rejection.size() &&
              serial.output.compare(serial.output.size() - rejection.size(), rejection.size(), rejection) == 0;
          if (valid ? !(dut.led_o == 2 && dut.boot_unlocked_o && has("SHA256 OK") && has("ECDSA OK") &&
                        has("MLDSA OK") && has("HMAC AND AES OK") && has("CORRECT FIRMWARE Booted"))
                    : !(dut.led_o == 15 && dut.record_cleared_o && !has("HANDOFF") &&
                        rejected)) {
            throw std::runtime_error("Wrong UART, LED, lock state, or plaintext state");
          }
          if (expected == "DIGEST" || expected == "ROLLBACK") {
            std::string progress = "SECURE BOOT\nReading firmware manifest from SPI flash\n"
                "Checking firmware version: image=" + std::to_string(flash.manifest_word(12)) +
                ", minimum=2\n";
            if (expected == "ROLLBACK") {
              progress += "Image version is below the minimum\n";
            } else {
              progress += "Version check passed\nReading firmware payload: " +
                  std::to_string(flash.manifest_word(16)) + " bytes\n"
                  "Checking payload SHA-256\nSHA-256 mismatch\n";
            }
            if (serial.output != progress + rejection) {
              throw std::runtime_error("Incorrect UART rejection trace: " + serial.output);
            }
          }
          std::cout << "PASS after " << cycle << " clocks\n" << std::flush;
          finished = true;
          break;
        }
      }
      if (!finished) throw std::runtime_error("Timed out waiting for boot verdict: " + serial.output);
    }
    dut.final();
    trace.close();
    return 0;
  } catch (const std::exception &error) {
    std::cerr << "FAIL: " << error.what() << '\n';
    return 1;
  }
}
