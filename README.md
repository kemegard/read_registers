# GLOBAL Peripherals Register Reader

Python script to read and display register values from GLOBAL peripherals on nRF54L15 using `nrfutil device read`.

## Features

- **Auto-discovery**: Automatically discovers all GLOBAL_*_S peripherals in the SVD file
- **Flexible filtering**: Read specific peripherals, filter by pattern, or read all
- **Register filtering**: Filter to read only ENABLE registers with --only_enable
- **Smart display**: Hides zero-value registers by default (can be shown with --show_null)
- **SVD parsing**: Parses nrf54l15_application.svd to extract register definitions
- **Multiple peripherals**: Read multiple peripherals in one run with summary

## Usage

### List all available peripherals
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --list
```

### Read a specific peripheral
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_DPPIC00_S
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_TIMER00_S
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_GRTC_S
```

### Read all peripherals matching a pattern
```bash
# All DPPIC peripherals (00, 10, 20, 30)
python read_global_registers.py --svd-file nrf54l15_application.svd --filter DPPIC

# All TIMER peripherals
python read_global_registers.py --svd-file nrf54l15_application.svd --filter TIMER

# All TIMER or EGU peripherals (using regex OR)
python read_global_registers.py --svd-file nrf54l15_application.svd --filter "TIMER|EGU"

# All SPI peripherals (SPIM and SPIS)
python read_global_registers.py --svd-file nrf54l15_application.svd --filter SPI
```

### Read all GLOBAL peripherals (warning: slow!)
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --all
```

### Show registers with zero values
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_DPPIC00_S --show_null
python read_global_registers.py --svd-file nrf54l15_application.svd --filter DPPIC --show_null
```

### Read only ENABLE registers
```bash
# Read ENABLE register from all SPIM peripherals
python read_global_registers.py --svd-file nrf54l15_application.svd --filter SPIM --only_enable

# Read ENABLE register from all peripherals (slow!)
python read_global_registers.py --svd-file nrf54l15_application.svd --all --only_enable

# Read ENABLE register from specific peripheral
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_SPIM00_S --only_enable
```

### Use a custom SVD file
```bash
# Use a different SVD file
python read_global_registers.py --svd-file path/to/custom.svd --list
python read_global_registers.py --svd-file path/to/nrf9160.svd --filter TIMER
```

## Output Format

For each register with a non-zero value (or all registers if --show_null is used):
```
REGISTER_NAME (0xADDRESS) Value: 0xVALUE
```

Example:
```
CHEN (0x50042500) Value: 0x00000000
CHENSET (0x50042504) Value: 0x00000001
```

## Examples

### Example 1: Check which DPPIC channels are enabled
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --filter DPPIC
```

### Example 2: Read all timer configuration
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --filter TIMER
```

### Example 3: Check specific peripheral configuration
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_RADIO_S
```

### Example 4: Check which peripherals are enabled
```bash
python read_global_registers.py --svd-file nrf54l15_application.svd --filter "SPIM|TIMER|UARTE" --only_enable
```

## Requirements

- Python 3.6+
- nrfutil command-line tool
- nRF54L15 device connected via debugger
- SVD file (e.g., nrf54l15_application.svd, nrf54l15_flpr.svd)
  - Must be specified with --svd-file parameter
  - Location: modules/hal/nordic/nrfx/bsp/stable/mdk/

## Notes

- TASKS registers (write-only) are skipped
- TASKS_CHG registers in DPPIC are filtered out
- Registers with value 0x00000000 are hidden by default (use --show_null to show them)
- The script supports derived peripherals (e.g., GLOBAL_DPPIC10_S derives from GLOBAL_DPPIC00_NS)
