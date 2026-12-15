set clock_name __VIRTUAL_CLK__
set port_args ""
if { [info exists ::env(CLOCK_PORT)] && $::env(CLOCK_PORT) ne "" } {
    set port_count [llength $::env(CLOCK_PORT)]

    if { $port_count == "0" } {
        puts "\[WARNING] No CLOCK_PORT found. A dummy clock will be used."
    } elseif { $port_count != "1" } {
        puts "\[WARNING] Multi-clock files are not currently supported by the base SDC file. Only the first clock will be constrained."
    }

    if { $port_count > "0" } {
        set ::clock_name [lindex $::env(CLOCK_PORT) 0]
    }
    
    set port_args [get_ports $clock_name]
    puts "\[INFO] Using clock $clock_name"
    
    set clk_input [get_port $clock_name]
    set clk_indx [lsearch [all_inputs] $clk_input]
    set all_inputs_wo_clk [lreplace [all_inputs] $clk_indx $clk_indx ""]

    # For now, LibreLane doesn't know what port the reset is
    #set rst_input [get_port resetn]
    #set rst_indx [lsearch [all_inputs] $rst_input]
    #set all_inputs_wo_clk_rst [lreplace $all_inputs_wo_clk $rst_indx $rst_indx ""]
    set all_inputs_wo_clk_rst $all_inputs_wo_clk

    if { ![info exists ::env(SYNTH_CLK_DRIVING_CELL)] } {
        set ::env(SYNTH_CLK_DRIVING_CELL) $::env(SYNTH_DRIVING_CELL)
    }

    set_driving_cell \
      -lib_cell [lindex [split $::env(SYNTH_CLK_DRIVING_CELL) "/"] 0] \
      -pin [lindex [split $::env(SYNTH_CLK_DRIVING_CELL) "/"] 1] \
      $clk_input
} else {
    set all_inputs_wo_clk [all_inputs]
    set all_inputs_wo_clk_rst $all_inputs_wo_clk
}
create_clock {*}$port_args -name $clock_name -period $::env(CLOCK_PERIOD)

set input_delay_value [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
set output_delay_value [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
puts "\[INFO] Setting output delay to: $output_delay_value"
puts "\[INFO] Setting input delay to: $input_delay_value"

set_max_fanout $::env(MAX_FANOUT_CONSTRAINT) [current_design]
if { [info exists ::env(MAX_TRANSITION_CONSTRAINT)] } {
    set_max_transition $::env(MAX_TRANSITION_CONSTRAINT) [current_design]
}
if { [info exists ::env(MAX_CAPACITANCE_CONSTRAINT)] } {
    set_max_capacitance $::env(MAX_CAPACITANCE_CONSTRAINT) [current_design]
} 

# correct resetn
set clocks [get_clocks $clock_name]

set_input_delay $input_delay_value -clock $clocks $all_inputs_wo_clk_rst
set_output_delay $output_delay_value -clock $clocks [all_outputs]

set_driving_cell \
    -lib_cell [lindex [split $::env(SYNTH_DRIVING_CELL) "/"] 0] \
    -pin [lindex [split $::env(SYNTH_DRIVING_CELL) "/"] 1] \
    $all_inputs_wo_clk_rst

set cap_load [expr $::env(OUTPUT_CAP_LOAD) / 1000.0]
puts "\[INFO] Setting load to: $cap_load"
set_load $cap_load [all_outputs]

puts "\[INFO] Setting clock uncertainty to: $::env(CLOCK_UNCERTAINTY_CONSTRAINT)"
set_clock_uncertainty $::env(CLOCK_UNCERTAINTY_CONSTRAINT) $clocks

puts "\[INFO] Setting clock transition to: $::env(CLOCK_TRANSITION_CONSTRAINT)"
set_clock_transition $::env(CLOCK_TRANSITION_CONSTRAINT) $clocks

puts "\[INFO] Setting timing derate to: $::env(TIME_DERATING_CONSTRAINT)%"
set_timing_derate -early [expr 1-[expr $::env(TIME_DERATING_CONSTRAINT) / 100.0]]
set_timing_derate -late [expr 1+[expr $::env(TIME_DERATING_CONSTRAINT) / 100.0]]

if { [info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS) } {
    unset_propagated_clock [all_clocks]
} else {
    set_propagated_clock [all_clocks]
}


###############################################################################
# Loom (W-221): everything above is LibreLane 3.1.0.dev8's base.sdc, unchanged.
# One timing exception follows; every other path keeps the base constraints.
#
# Setup false path from the instruction memory macro's read data (A_DOUT) to
# the 16 host debug read data flops (u_loom.h_dbg_rdata). In loom_core.v
# (erx 4e5da76) A_DOUT reaches h_dbg_rdata only through the D-stage decode of
# the register-A address:
#   L303  ird = imem_rdata (= A_DOUT)
#   L489  rf_ra_addr = vd ? d_f_ra : h_dbg_reg[2:0]
#   L1345 dbg_rd_done = h_dbg_req & ~h_dbg_wr & ~h_dbg_ack
#                       & (~dbg_is_reg | dbg_running | ~vd)
#   L1356 h_dbg_rdata <= (dbg_is_reg & ~dbg_running) ? rf_rd_a : dbg_rd_other
# When vd = 0 the address is h_dbg_reg, not A_DOUT. When vd = 1, the flops
# either hold (dbg_rd_done = 0) or load dbg_rd_other (dbg_rd_done = 1 needs
# ~dbg_is_reg or dbg_running, and then the mux does not select rf_rd_a). So the
# value h_dbg_rdata captures never depends on A_DOUT. Hold stays timed.
# h_dbg_reg -> h_dbg_rdata and the A_DOUT -> op_a / irx paths stay timed.
#
# Objects are found by names that survive synthesis and resizing: the macro
# instance (fixed in config.json MACROS) and the flops whose Q pin drives a
# net named u_loom.h_dbg_rdata*. If either count is not 16 the exception is
# skipped with a warning (the design is then timed as with the base SDC).
###############################################################################
set loom_sram {u_loom.u_imem.g_macro.u_macro.sram}
set loom_dout [get_pins -quiet "$loom_sram/A_DOUT*"]
set loom_dbg_ff {}
foreach loom_net [get_nets -quiet {u_loom.h_dbg_rdata*}] {
    foreach loom_pin [get_pins -quiet -of_objects $loom_net] {
        if { [get_property $loom_pin direction] eq "output"
             && [string match {*/Q} [get_full_name $loom_pin]] } {
            lappend loom_dbg_ff [get_cells -of_objects $loom_pin]
        }
    }
}
if { [llength $loom_dout] == 16 && [llength $loom_dbg_ff] == 16 } {
    puts "\[INFO] Loom W-221: setup false path A_DOUT (16 pins) -> h_dbg_rdata (16 flops)"
    set_false_path -setup -through $loom_dout -to $loom_dbg_ff
} else {
    puts "\[WARNING] Loom W-221: found [llength $loom_dout] A_DOUT pins and [llength $loom_dbg_ff] h_dbg_rdata flops (want 16 and 16); exception NOT applied"
}
