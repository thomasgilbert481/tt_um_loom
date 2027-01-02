# SPDX-License-Identifier: Apache-2.0
"""L3-UART-TX/RX, L3-SPI-MASTER, L3-SPI-SLAVE and L3-I2C-MASTER on the RTL.

The M2 exit criterion (``docs/PLAN.md``) is that the firmware passes its L3
tests "with data moving through the SPI host port". This module runs the very
bodies pytest runs on the golden model (``tools/tests/test_fw_uart.py``,
``test_fw_spi.py``, ``test_fw_spi_slave.py``, ``test_fw_i2c.py``) against
``src/`` instead: nothing is re-written here, the bodies simply get the RTL
backend (``test/rtl_bench.py``), so

* ``RtlBench`` clocks ``tb.v`` one edge per bench cycle and resolves the pads
  exactly as ``tools.protomodels.bench.Bench`` does for the model, and the
  unchanged ``tools.protomodels`` UART, SPI and I2C models sit on those pads;
* ``tools.loomhost.SimTransport`` clocks every host byte - the program image,
  the tick CSRs, ``RUN``, the FIFO pushes and pops, ``BADOP`` - through the
  real SPI pads (``ui_in[4:6]``, ``uo_out[7]``) of the design;
* the bodies run in a thread (``cocotb.task.bridge``) so that they can stay
  synchronous, and every ``bench.step`` enters the simulator through
  ``cocotb.task.resume``. See ``rtl_bench.py`` for why.

Each scenario resets the chip, loads its program through the host port and
runs it, so a failure here is a failure of the RTL, the firmware or the host
library, never of a previous test.

Scenarios marked ``model_only`` in those modules are skipped, with the reason
in the mark: a simulated clock costs a fraction of a millisecond here, so the
115200-baud UART cases (434 clocks a bit) and the middle of the SPI mode
sweep would cost minutes and prove what their faster siblings already prove.
Everything else runs on both backends, error cases included: UART framing
error, overrun, glitch and break; I2C NACK, refused data byte, clock
stretching and stuck-SCL timeout; SPI slave idle byte, dropped byte and a
transaction cut off in the middle of a byte.

``LOOM_FW_SET`` chooses the set: unset or ``default`` as above;
``model_only`` runs only the skipped scenarios, for the one long run that
shows they pass on the RTL too (``docs/PLAN.md`` M4); ``all`` runs both.
``LOOM_FW_ONLY`` (a comma-separated list of module names, such as
``test_fw_spi_slave``) keeps only those modules, for checking one program.
``LOOM_FW_SHARD=K/N`` keeps every Nth selected scenario starting at index
K, so N jobs with K = 0 .. N-1 run every scenario exactly once; the CI
test workflow uses it because the whole set no longer fits in one six-hour
GitHub Actions job.
"""

import logging
import os
import sys

import cocotb

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from rtl_bench import RtlBackend, run_body                        # noqa: E402
from tools.tests import test_fw_i2c, test_fw_spi                  # noqa: E402
from tools.tests import test_fw_spi_slave, test_fw_uart           # noqa: E402
from tools.tests import test_fw_ps2, test_fw_ws2812               # noqa: E402
from tools.tests import test_fw_jtag, test_fw_swd                 # noqa: E402
from tools.tests import test_fw_usb                               # noqa: E402
from tools.tests import test_fw_i2c_slave, test_fw_can            # noqa: E402
from tools.tests import test_fw_manchester                        # noqa: E402
from tools.tests import test_fw_four_at_once                      # noqa: E402
from tools.tests import test_fw_pmod                              # noqa: E402
from tools.tests import test_fw_ir_nec                            # noqa: E402
from tools.tests import test_fw_onewire                           # noqa: E402
from tools.tests import test_fw_lin                               # noqa: E402
from tools.tests import test_fw_hdlc                              # noqa: E402
from tools.tests import test_fw_wiegand                           # noqa: E402
from tools.tests import test_fw_dmx                               # noqa: E402
from tools.tests import test_fw_dshot                             # noqa: E402
from tools.tests import test_fw_sent                              # noqa: E402
from tools.tests import test_fw_bridge_uart_dmx                   # noqa: E402
from tools.tests import test_fw_four_at_once_d035                 # noqa: E402
from tools.tests import test_fw_hot_swap                          # noqa: E402
from tools.tests import test_fw_dali                              # noqa: E402
from tools.tests import test_fw_ir_rc                             # noqa: E402
from tools.tests import test_fw_dcc                               # noqa: E402
from tools.tests import test_fw_modbus                            # noqa: E402
from tools.tests import test_fw_sdi12                             # noqa: E402
from tools.tests import test_fw_quadrature                        # noqa: E402
from tools.tests import test_fw_mdio                              # noqa: E402
from tools.tests import test_fw_audio                             # noqa: E402
from tools.tests import test_fw_bridge_wiegand_uart               # noqa: E402
from tools.tests import test_fw_bridge_ir_ws2812                  # noqa: E402
from tools.tests import test_fw_bridge_dshot_uart                 # noqa: E402
from tools.tests import test_fw_arinc429                          # noqa: E402
from tools.tests import test_fw_mil1553                           # noqa: E402
from tools.tests import test_fw_biss                              # noqa: E402
from tools.tests import test_fw_sbus                              # noqa: E402
from tools.tests import test_fw_dht22                             # noqa: E402
from tools.tests import test_fw_hx711                             # noqa: E402
from tools.tests import test_fw_tm1637                            # noqa: E402
from tools.tests import test_fw_ir_sirc                           # noqa: E402
from tools.tests import test_fw_knx                               # noqa: E402
from tools.tests import test_fw_iolink                            # noqa: E402
from tools.tests import test_fw_adb                               # noqa: E402
from tools.tests import test_fw_irda                              # noqa: E402
from tools.tests import test_fw_hdq                               # noqa: E402
from tools.tests import test_fw_joybus                            # noqa: E402
from tools.tests import test_fw_cec                               # noqa: E402
from tools.tests import test_fw_hd44780                           # noqa: E402
from tools.tests import test_fw_psi5                              # noqa: E402
from tools.tests import test_fw_cppm                              # noqa: E402
from tools.tests import test_fw_bell202                           # noqa: E402
from tools.tests import test_fw_ds1302                            # noqa: E402
from tools.tests import test_fw_morse                             # noqa: E402
from tools.tests import test_fw_microwire                         # noqa: E402
from tools.tests import test_fw_baudot                            # noqa: E402
from tools.tests import test_fw_x10                               # noqa: E402
from tools.tests import test_fw_padctl                            # noqa: E402
from tools.tests import test_fw_em4100                            # noqa: E402
from tools.tests import test_fw_ax25                              # noqa: E402
from tools.tests import test_fw_pocsag                            # noqa: E402
from tools.tests import test_fw_sdcard                            # noqa: E402
from tools.tests import test_fw_hub75                             # noqa: E402
from tools.tests import test_fw_vga                               # noqa: E402
from tools.tests import test_fw_composite                         # noqa: E402
from tools.tests import test_fw_spdif                             # noqa: E402
from tools.tests import test_fw_i3c                               # noqa: E402
from tools.tests import test_fw_iec62056                          # noqa: E402
from tools.tests import test_fw_lego_pf                           # noqa: E402
from tools.tests import test_fw_dtmf                              # noqa: E402
from tools.tests import test_fw_swim                              # noqa: E402
from tools.tests import test_fw_centronics                        # noqa: E402
from tools.tests import test_fw_gpib                              # noqa: E402
from tools.tests import test_fw_zxtape                            # noqa: E402
from tools.tests import test_fw_cbm_iec                           # noqa: E402
from tools.tests import test_fw_irig                              # noqa: E402
from tools.tests import test_fw_dcf77                             # noqa: E402
from tools.tests import test_fw_kcs                               # noqa: E402
from tools.tests import test_fw_j1708                             # noqa: E402
from tools.tests import test_fw_bldc                              # noqa: E402
from tools.tests import test_fw_j1850                             # noqa: E402
from tools.tests import test_fw_callerid                          # noqa: E402
from tools.tests import test_fw_lanc                              # noqa: E402
from tools.tests import test_fw_rdm                               # noqa: E402
from tools.tests import test_fw_ltc                               # noqa: E402
from tools.tests import test_fw_endat                             # noqa: E402
from tools.tests import test_fw_mdb                               # noqa: E402
from tools.tests import test_fw_kline                             # noqa: E402
from tools.tests import test_fw_nmea                              # noqa: E402
from tools.tests import test_fw_mbp                               # noqa: E402
from tools.tests import test_fw_magstripe                         # noqa: E402
from tools.tests import test_fw_wspr                              # noqa: E402
from tools.tests import test_fw_psk31                             # noqa: E402
from tools.tests import test_fw_unio                              # noqa: E402
from tools.tests import test_fw_tlc5940                           # noqa: E402
from tools.tests import test_fw_feldhell                          # noqa: E402
from tools.tests import test_fw_sstv                              # noqa: E402
from tools.tests import test_fw_xy2                               # noqa: E402
from tools.tests import test_fw_mstp                              # noqa: E402
from tools.tests import test_fw_stepper                           # noqa: E402
from tools.tests import test_fw_tenbaset_link                     # noqa: E402
from tools.tests import test_fw_eth_tx                            # noqa: E402
from tools.tests import test_fw_eth_rx                            # noqa: E402
from tools.tests import test_fw_eth_echo                          # noqa: E402
from tools.tests import test_fw_hc595_seg7                        # noqa: E402
from tools.tests import test_fw_mfm                               # noqa: E402
from tools.tests import test_fw_gen2                              # noqa: E402
from tools.tests import test_fw_ieee802154                        # noqa: E402
from tools.tests import test_fw_rds                               # noqa: E402
from tools.tests import test_fw_iso14443a                         # noqa: E402
from tools.tests import test_fw_crsf                              # noqa: E402
from tools.tests import test_fw_spdif_rx                          # noqa: E402
from tools.tests import test_fw_midi                              # noqa: E402
from tools.tests import test_fw_iso7816                           # noqa: E402
from tools.tests import test_fw_ps2dev                            # noqa: E402
from tools.tests import test_fw_sport                             # noqa: E402
from tools.tests import test_fw_srxl2                             # noqa: E402
from tools.tests import test_fw_cctalk                            # noqa: E402
from tools.tests import test_fw_atari_sio                         # noqa: E402
from tools.tests import test_fw_amiga_kbd                         # noqa: E402
from tools.tests import test_fw_mbus                              # noqa: E402
from tools.tests import test_fw_profibus                          # noqa: E402
from tools.tests import test_fw_loconet                           # noqa: E402
from tools.tests import test_fw_mm                                # noqa: E402
from tools.tests import test_fw_xtkbd                             # noqa: E402
from tools.tests import test_fw_pjon                              # noqa: E402
from tools.tests import test_fw_hart                              # noqa: E402
from tools.tests import test_fw_j1850pwm                          # noqa: E402
from tools.tests import test_fw_opentherm                         # noqa: E402
from tools.tests import test_fw_tilink                            # noqa: E402
from tools.tests import test_fw_asi                               # noqa: E402
from tools.tests import test_fw_psx                               # noqa: E402
from tools.tests import test_fw_pulse_dial                        # noqa: E402
from tools.tests import test_fw_somfy                             # noqa: E402
from tools.tests import test_fw_m0110                             # noqa: E402
from tools.tests import test_fw_updi                              # noqa: E402
from tools.tests import test_fw_oregon                            # noqa: E402
from tools.tests import test_fw_bell103                           # noqa: E402
from tools.tests import test_fw_df1                               # noqa: E402
from tools.tests import test_fw_wwvb                              # noqa: E402
from tools.tests import test_fw_hpil                              # noqa: E402
from tools.tests import test_fw_ltalk                             # noqa: E402
from tools.tests import test_fw_maple                             # noqa: E402
from tools.tests import test_fw_zwave                             # noqa: E402
from tools.tests import test_fw_a717                              # noqa: E402
from tools.tests import test_fw_disk2                             # noqa: E402
from tools.tests import test_fw_nexa                              # noqa: E402
from tools.tests import test_fw_adsb                              # noqa: E402
from tools.tests import test_fw_c64tape                           # noqa: E402
from tools.tests import test_fw_ethping                           # noqa: E402
from tools.tests import test_fw_fdxb                              # noqa: E402
from tools.tests import test_fw_gbprinter                         # noqa: E402
from tools.tests import test_fw_cc608                             # noqa: E402
from tools.tests import test_fw_flexray                           # noqa: E402
from tools.tests import test_fw_nfcv                              # noqa: E402
from tools.tests import test_fw_qspi                              # noqa: E402
from tools.tests import test_fw_usbpd                             # noqa: E402
from tools.tests import test_fw_vitc                              # noqa: E402
from tools.tests import test_fw_msf                               # noqa: E402
from tools.tests import test_fw_tpi                               # noqa: E402
from tools.tests import test_fw_dxl                               # noqa: E402
from tools.tests import test_fw_pt2262                            # noqa: E402
from tools.tests import test_fw_canfd                             # noqa: E402
from tools.tests import test_fw_canfd_rx                          # noqa: E402
from tools.tests import test_fw_qi                                # noqa: E402
from tools.tests import test_fw_wmbus                             # noqa: E402
from tools.tests import test_fw_t5577                             # noqa: E402
from tools.tests import test_fw_iebus                             # noqa: E402
from tools.tests import test_fw_same                              # noqa: E402
from tools.tests import test_fw_dcs                               # noqa: E402
from tools.tests import test_fw_navtex                            # noqa: E402
from tools.tests import test_fw_keeloq                            # noqa: E402
from tools.tests import test_fw_cltu                              # noqa: E402
from tools.tests import test_fw_jjy                               # noqa: E402
from tools.tests import test_fw_smbus                             # noqa: E402
from tools.tests import test_fw_ble                               # noqa: E402
from tools.tests import test_fw_oqpsk                             # noqa: E402
from tools.tests import test_fw_itm                               # noqa: E402
from tools.tests import test_fw_ais                               # noqa: E402
from tools.tests import test_fw_modeac                            # noqa: E402
from tools.tests import test_fw_dsc                               # noqa: E402
from tools.tests import test_fw_sgpio                             # noqa: E402
from tools.tests import test_fw_ebus                              # noqa: E402
from tools.tests import test_fw_ibus                              # noqa: E402
from tools.tests import test_fw_insteon                           # noqa: E402
from tools.tests import test_fw_acars                             # noqa: E402
from tools.tests import test_fw_tpms                              # noqa: E402
from tools.tests import test_fw_daikin                            # noqa: E402
from tools.tests import test_fw_sarsat                            # noqa: E402
from tools.tests import test_fw_flex                              # noqa: E402
from tools.tests import test_fw_dpaux                             # noqa: E402
from tools.tests import test_fw_wol                               # noqa: E402
from tools.tests import test_fw_enocean                           # noqa: E402
from tools.tests import test_fw_mavlink                           # noqa: E402
from tools.tests import test_fw_rcmm                              # noqa: E402
from tools.tests import test_fw_icsp                              # noqa: E402
from tools.tests import test_fw_bdm                               # noqa: E402
from tools.tests import test_fw_g3ruh                             # noqa: E402
from tools.tests import test_fw_dnp3                              # noqa: E402
from tools.tests import test_fw_ubx                               # noqa: E402
from tools.tests import test_fw_iec101                            # noqa: E402
from tools.tests import test_fw_osdp                              # noqa: E402
from tools.tests.fw_backend import scenarios                      # noqa: E402

MODULES = (test_fw_uart, test_fw_spi, test_fw_spi_slave, test_fw_i2c,
           test_fw_ws2812, test_fw_ps2, test_fw_jtag, test_fw_swd,
           test_fw_usb, test_fw_i2c_slave, test_fw_can, test_fw_manchester,
           test_fw_pmod,
           test_fw_four_at_once, test_fw_ir_nec, test_fw_onewire,
           test_fw_lin, test_fw_hdlc, test_fw_wiegand, test_fw_dmx,
           test_fw_dshot, test_fw_sent,
           test_fw_bridge_uart_dmx, test_fw_four_at_once_d035,
           test_fw_hot_swap, test_fw_dali, test_fw_ir_rc, test_fw_dcc,
           test_fw_modbus, test_fw_sdi12, test_fw_quadrature,
           test_fw_mdio, test_fw_audio, test_fw_bridge_wiegand_uart,
           test_fw_bridge_ir_ws2812, test_fw_bridge_dshot_uart,
           test_fw_arinc429, test_fw_mil1553, test_fw_biss, test_fw_sbus,
           test_fw_dht22, test_fw_hx711, test_fw_tm1637, test_fw_ir_sirc,
           test_fw_knx, test_fw_iolink, test_fw_adb, test_fw_irda,
           test_fw_hdq, test_fw_joybus, test_fw_cec, test_fw_hd44780,
           test_fw_psi5, test_fw_cppm, test_fw_bell202, test_fw_ds1302,
           test_fw_morse, test_fw_microwire, test_fw_baudot, test_fw_x10,
           test_fw_padctl, test_fw_em4100, test_fw_ax25, test_fw_pocsag,
           test_fw_hub75, test_fw_vga, test_fw_composite,
           test_fw_iec62056, test_fw_lego_pf,
           test_fw_dtmf, test_fw_swim, test_fw_centronics, test_fw_gpib,
           test_fw_zxtape, test_fw_cbm_iec, test_fw_irig, test_fw_dcf77,
           test_fw_kcs, test_fw_j1708, test_fw_bldc, test_fw_j1850,
           test_fw_callerid, test_fw_lanc, test_fw_rdm, test_fw_ltc,
           test_fw_endat, test_fw_mdb, test_fw_kline, test_fw_nmea,
           test_fw_mbp, test_fw_magstripe, test_fw_wspr, test_fw_psk31,
           test_fw_unio, test_fw_tlc5940, test_fw_feldhell, test_fw_sstv,
           test_fw_xy2, test_fw_mstp, test_fw_spdif, test_fw_i3c,
           test_fw_stepper, test_fw_tenbaset_link, test_fw_eth_tx,
           test_fw_eth_rx, test_fw_eth_echo, test_fw_hc595_seg7, test_fw_mfm, test_fw_gen2,
           test_fw_ieee802154, test_fw_rds, test_fw_iso14443a, test_fw_crsf,
           test_fw_spdif_rx, test_fw_midi, test_fw_iso7816, test_fw_ps2dev,
           test_fw_sport, test_fw_cctalk, test_fw_atari_sio, test_fw_amiga_kbd,
           test_fw_mbus, test_fw_profibus, test_fw_loconet,
           test_fw_mm, test_fw_xtkbd, test_fw_pjon, test_fw_hart,
           test_fw_j1850pwm, test_fw_opentherm,
           test_fw_tilink, test_fw_asi, test_fw_psx, test_fw_pulse_dial,
           test_fw_somfy, test_fw_m0110, test_fw_updi, test_fw_oregon,
           test_fw_bell103, test_fw_df1, test_fw_wwvb, test_fw_hpil,
           test_fw_ltalk, test_fw_maple, test_fw_zwave,
           test_fw_sdcard, test_fw_disk2,
           test_fw_nexa,
           test_fw_adsb, test_fw_a717,
           test_fw_c64tape, test_fw_ethping, test_fw_fdxb,
           test_fw_gbprinter, test_fw_cc608, test_fw_flexray,
           test_fw_nfcv, test_fw_srxl2, test_fw_qspi,
           test_fw_usbpd, test_fw_vitc, test_fw_msf,
           test_fw_tpi,
           test_fw_dxl,
           test_fw_pt2262,
           test_fw_canfd,
           test_fw_canfd_rx,
           test_fw_qi,
           test_fw_wmbus,
           test_fw_t5577,
           test_fw_iebus,
           test_fw_same,
           test_fw_dcs,
           test_fw_navtex,
           test_fw_keeloq,
           test_fw_cltu,
           test_fw_jjy,
           test_fw_smbus,
           test_fw_ble,
           test_fw_oqpsk,
           test_fw_itm,
           test_fw_ais,
           test_fw_modeac,
           test_fw_dsc,
           test_fw_sgpio,
           test_fw_ebus,
           test_fw_ibus,
           test_fw_insteon,
           test_fw_acars,
           test_fw_tpms,
           test_fw_daikin,
           test_fw_sarsat,
           test_fw_flex,
           test_fw_dpaux,
           test_fw_wol,
           test_fw_enocean,
           test_fw_mavlink,
           test_fw_rcmm,
           test_fw_icsp,
           test_fw_bdm,
           test_fw_g3ruh,
           test_fw_dnp3,
           test_fw_ubx,
           test_fw_iec101,
           test_fw_osdp)


def _make(scenario):
    """One cocotb test that runs ``scenario`` on the RTL backend."""

    async def run(dut):
        await run_body(dut, scenario.func, RtlBackend(dut), **scenario.kwargs)

    run.__name__ = run.__qualname__ = scenario.name
    run.__module__ = __name__
    run.__doc__ = "%s on the RTL%s" % (
        scenario.module, "" if not scenario.kwargs else
        " (" + ", ".join("%s=%s" % kv for kv in scenario.kwargs.items()) + ")")
    return cocotb.test()(run)


#: ``(name, reason)`` of every scenario that runs on the golden model only.
SKIPPED = []

_SET = os.environ.get("LOOM_FW_SET", "default")
_ONLY = [m for m in os.environ.get("LOOM_FW_ONLY", "").split(",") if m]
if _ONLY:
    _unknown = set(_ONLY) - {m.__name__.rsplit(".", 1)[-1] for m in MODULES}
    if _unknown:
        raise RuntimeError("LOOM_FW_ONLY names no such module: %s" % sorted(_unknown))
    MODULES = tuple(m for m in MODULES if m.__name__.rsplit(".", 1)[-1] in _ONLY)
_SHARD = os.environ.get("LOOM_FW_SHARD", "")
if _SHARD:
    try:
        _k, _n = (int(x) for x in _SHARD.split("/"))
    except ValueError:
        raise RuntimeError("LOOM_FW_SHARD=%r: expected K/N" % _SHARD) from None
    if not 0 <= _k < _n:
        raise RuntimeError("LOOM_FW_SHARD=%r: need 0 <= K < N" % _SHARD)
if _SET not in ("default", "model_only", "all"):
    raise RuntimeError("LOOM_FW_SET=%r: expected default, model_only or all" % _SET)

_index = -1
for _module in MODULES:
    for _scenario in scenarios(_module):
        if _scenario.model_only and _SET == "default":
            SKIPPED.append((_scenario.name, _scenario.model_only))
            continue
        if not _scenario.model_only and _SET == "model_only":
            continue
        _index += 1
        if _SHARD and _index % _n != _k:
            continue
        if _scenario.name in globals():
            raise RuntimeError("two firmware scenarios are called %r" % _scenario.name)
        globals()[_scenario.name] = _make(_scenario)

_log = logging.getLogger("cocotb.test_fw")
for _name, _reason in SKIPPED:
    _log.info("model only, not run here: %s (%s)", _name, _reason)
