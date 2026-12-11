
from typing import Union, List, Dict
from pymodaq.control_modules.move_utility_classes import (DAQ_Move_base, comon_parameters_fun,
                                                          main, DataActuatorType, DataActuator)

from pymodaq_utils.utils import ThreadCommand  # object used to send info back to the main thread

from pymodaq_gui.parameter import Parameter

from pymeasure.instruments.redpitaya.redpitaya_scpi import RedPitayaScpi, AnalogOutputFastChannel

from pymodaq_data import Q_

from pymodaq_plugins_redpitaya.utils import Config

plugin_config = Config()

class DAQ_Move_RedpitayaSCPI(DAQ_Move_base):
    """ Instrument plugin class for Red Pitaya

       This object inherits all functionalities to communicate with PyMoDAQ’s DAQ_Move module through
       inheritance via DAQ_Move_base. It makes a bridge between the DAQ_Move module and the
       Python wrapper of a particular instrument.

       * Should be compatible with all redpitaya flavours using the SCPI communication protocol
       * Tested with Red Pitaya 2.00-37 OS | STEMlab 125-14 Pro (Gen 2) version
       * PyMoDAQ >= 5.0.5
       * Tested with Linux Ubuntu 24.04.1 LTS
       * Installation instruction:
        These instructions are valid when using an Ethernet cable to communicate with the Red Pitaya.
        The instrument is accessed using a TCP/IP Socket communication adapter, in the form: “TCPIP::x.y.z.k::port::SOCKET”
        - x.y.z.k is the IP address of the SCPI server (that should be activated on the board)
        - port is the TCP/IP port number, usually 5000
        To activate the use of the Red Pitaya:
        1. Connect the redpitaya to your computer/network with an ethernet cable.
        2. Enter the url address written on the network plug (on the Red Pitaya)
           It should be something like “RP-F0B462.LOCAL/”
        3. Browse the menu, open the System application then the Network manager application
           Look at the ip_address, and modify the config_template
        4. Return to the menu, open the Development application and activate the SCPI server.
        5. You can now run daq_move_RedpiatayaSCPI.py

    Attributes:
    -----------
    controller: object
        The particular object that allow the communication with the hardware, in general a python wrapper around the
         hardware library.
       """

    is_multiaxes = True
    _axis_names: Union[List[str], Dict[str, int]] = ['amplitude', 'frequency','offset']
    _controller_units: Union[str, List[str]] = ['V','Hz','V']
    _epsilon: Union[float, List[float]] = [0.0025, 0.000001, 0.0025] # Detailing a resolution 0.25mV and 1uHz.
    data_actuator_type = DataActuatorType.DataActuator

    params = [   {'title': 'IP Address:', 'name': 'ip_address', 'type': 'str',
                  'value': plugin_config('ip_address')},
                 {'title': 'Port:', 'name': 'port', 'type': 'int', 'value': plugin_config('port')},
                 {'title': 'Board name:', 'name': 'bname', 'type': 'str', 'readonly': True},

                 {'title': 'Board Generation', 'name': 'gen', 'type': 'list', 'limits': {'Original': 1, 'Gen 2': 2},
                  'value': plugin_config('generation')},

                 {'title': 'Channel', 'name': 'channel', 'type': 'list', 'limits':{'1': 1, '2': 2},
                  'value': plugin_config('generator', 'channel')},

                 {'title': 'Gen Trigger:', 'name': 'gen_trigger', 'type': 'list',
                  'limits': AnalogOutputFastChannel.GEN_TRIGGER_SOURCES, 'value': plugin_config('generator', 'gen_trigger')},  #[Type]: "not working at the moment"},
                 {'title': 'Enable', 'name': 'enable', 'type': 'bool', 'value': False },
                 {'title': 'Shape', 'name': 'shape', 'type': 'list',
                      'limits': AnalogOutputFastChannel.SHAPES, 'value': plugin_config('generator', 'shape')},
                 {'title': 'Offset', 'name': 'offset', 'type': 'float', 'limits' : AnalogOutputFastChannel.OFFSETS,
                  'value': plugin_config('generator', 'offset')},
                 {'title': 'Phase', 'name': 'phase', 'type': 'float', 'limits' : AnalogOutputFastChannel.PHASES,
                      'value': plugin_config('generator', 'phase')},
                 {'title': 'Dutycycle', 'name': 'dutycycle', 'type': 'float', 'limits' : AnalogOutputFastChannel.CYCLES,
                      'value': plugin_config('generator', 'cycle')},

                 {'title': 'Sweep', 'name': 'sweep_group', 'type': 'group', 'children': [
                     {'title': 'Sweep Mode', 'name': 'sweep_mode', 'type': 'list', 'limits': AnalogOutputFastChannel.SWEEP_MODES,
                      'value': plugin_config('sweep', 'sweep_modes')},
                     {'title': 'Sweep Start Frequency', 'name': 'sweep_start_frequency', 'type': 'float',
                      'limits': AnalogOutputFastChannel.FREQUENCIES,
                      'value': plugin_config('sweep', 'sweep_start_frequency')},
                     {'title': 'Sweep Stop Frequency', 'name': 'sweep_stop_frequency', 'type': 'float',
                      'limits': AnalogOutputFastChannel.FREQUENCIES,
                      'value': plugin_config('sweep', 'sweep_stop_frequency')},
                     {'title': 'Sweep Time (µs)', 'name': 'sweep_time', 'type': 'int',
                      'limits': [int(t) for t in AnalogOutputFastChannel.TIME],
                      'value': plugin_config('sweep', 'sweep_time'), 'readonly': False},
                     {'title': 'Sweep State', 'name': 'sweep_state', 'type': 'bool', 'value': False},
                     {'title': 'Sweep Direction', 'name': 'sweep_direction', 'type': 'list', 'limits': AnalogOutputFastChannel.DIRECTION,
                      'value': plugin_config('sweep', 'direction')},
                 ]},
                ] + comon_parameters_fun(is_multiaxes, axis_names=_axis_names, epsilon=_epsilon)
    # _epsilon is the initial default value for the epsilon parameter allowing pymodaq to know if the controller reached
    # the target value. It is the developer responsibility to put here a meaningful value

    def ini_attributes(self):
        self.controller: RedPitayaScpi = None
        pass

    def get_actuator_value(self):
        """Get the current value from the hardware with scaling conversion.

        Returns
        -------
        float: The position obtained after scaling conversion.
        """
        pos = DataActuator(data=getattr(self.aout, self.axis_name),
                           units=self.axis_unit)
        pos = self.get_position_with_scaling(pos)

        return pos

    def close(self):
        """Terminate the communication protocol"""
        self.aout.enable = False

    def commit_settings(self, param: Parameter):
        """Apply the consequences of a change of value in the detector settings

        Parameters
        ----------
        param: Parameter
            A given parameter (within detector_settings) whose value has been changed by the user
        """
        if param.name() == 'axis':
            if param.value() =='frequency':
                self.settings.child('bounds', 'min_bound').setValue(1e-6)
                self.settings.child('bounds', 'max_bound').setValue(50e6)
            elif param.value() == 'amplitude':
                self.settings.child('bounds', 'min_bound').setValue(0)
                self.settings.child('bounds', 'max_bound').setValue(self.settings['gen'])
            elif param.value() == 'offset':
                self.settings.child('bounds', 'min_bound').setValue(-self.settings['gen'])
                self.settings.child('bounds', 'max_bound').setValue(self.settings['gen'])
            self.settings.child('bounds', 'is_bounds').value()
            self.settings.child('bounds', 'is_bounds').setValue(True)

        elif param.name() == 'gen':
            self._apply_board_generation(param.value())
            if self.axis_name == 'amplitude':
                self.settings.child('bounds', 'min_bound').setValue(0)
                self.settings.child('bounds', 'max_bound').setValue(param.value())
            if self.axis_name == 'offset':
                self.settings.child('bounds', 'min_bound').setValue(-param.value())
                self.settings.child('bounds', 'max_bound').setValue(param.value())

        elif param.name() == 'channel':
            self._apply_board_generation(self.settings['gen'])

        elif param.name() == 'enable':
            self.aout.enable = param.value()
        elif param.name() == 'shape':
            self.aout.shape = param.value()
        elif param.name() == 'offset':
            self.aout.offset = param.value()
        elif param.name() == 'phase':
            self.aout.phase = param.value()
        elif param.name() == 'dutycycle':
            self.aout.dutycycle = param.value()
        elif param.name() == 'sweep_mode':
            self.aout.sweep_mode = param.value()
        elif param.name() == 'sweep_start_frequency':
            self.aout.sweep_start_frequency = param.value()
        elif param.name() == 'sweep_stop_frequency':
            self.aout.sweep_stop_frequency = param.value()
        elif param.name() == 'sweep_time':
            self.aout.sweep_time = int(param.value())
        elif param.name() == 'sweep_state':
            self.aout.sweep_state = param.value()
        elif param.name() == 'sweep_direction':
            self.aout.sweep_direction = param.value()
        elif param.name() == 'gen_trigger':
            # props = ('amplitude', 'frequency', 'offset', 'phase', 'dutycycle')
            # saved = {p: getattr(self.aout, p) for p in props}  # read before reset
            #
            # self.controller.output_reset()
            # self.aout.gen_trigger_source = param.value()
            # self._apply_board_generation(self.settings['gen'])
            # self.aout.shape = self.settings['shape']
            #
            # for p, v in saved.items():  # restore
            #     setattr(self.aout, p, v)
            #
            # self.aout.enable = self.settings['enable']
            self.controller.output_reset()
            self.aout.gen_trigger_source = param.value()
            # self._apply_board_generation(self.settings['gen'])
            self.aout.shape = self.settings['shape']
            # self.aout.offset = self.settings['offset']
            # self.move_abs(self.target_value)
            # if self.axis_name == 'amplitude':
            #     self.settings.child('bounds', 'min_bound').setValue(0)
            #     self.settings.child('bounds', 'max_bound').setValue(param.value())
            # if self.axis_name == 'offset':
            #     self.settings.child('bounds', 'min_bound').setValue(-param.value())
            #     self.settings.child('bounds', 'max_bound').setValue(param.value())
            # # re-set amplitude / frequency for the current axis here
            self.aout.enable = self.settings['enable']

    def _apply_board_generation(self, generation: int):
        """ Adapt the allowed amplitude range to the board: 1 V max for the original
        Red Pitaya, 2 V for the STEMlab 125-14 Pro (Gen 2). The ``amplitude_values`` property
        needs a pymeasure version with dynamic amplitude ranges."""
        self.aout.amplitude_values = [0, generation]
        self.aout.offset_values = [-generation, generation]

    @property
    def aout(self):
        """ It defines what output channel the user chose"""
        return self.controller.analog_out[self.settings['channel']]

    def ini_stage(self, controller=None):
        """Actuator communication initialization

        Parameters
        ----------
        controller: (object)
            custom object of a PyMoDAQ plugin (Slave case). None if only one actuator by controller (Master case)

        Returns
        -------
        info: str
        initialized: bool
            False if initialization failed otherwise True
        """

        if self.is_master:  # is needed when controller is master
            self.controller = RedPitayaScpi(ip_address=self.settings['ip_address']) #  arguments for instantiation!)
        else:
            self.controller = controller

        self._apply_board_generation(self.settings['gen'])
        self.aout.shape = self.settings['shape'] #plugin_config('generator', 'shape')

        if self.axis_name =='frequency':
            self.settings.child('bounds', 'min_bound').setValue(1e-6)
            self.settings.child('bounds', 'max_bound').setValue(50e6)
        elif self.axis_name == 'amplitude':
            self.settings.child('bounds', 'min_bound').setValue(0)
            self.settings.child('bounds', 'max_bound').setValue(self.settings['gen'])
        elif self.axis_name == 'offset':
            self.settings.child('bounds', 'min_bound').setValue(-self.settings['gen'])
            self.settings.child('bounds', 'max_bound').setValue(self.settings['gen'])
        self.settings.child('bounds', 'is_bounds').value()
        self.settings.child('bounds', 'is_bounds').setValue(True)
        self.settings.child('bounds', 'is_bounds').setOpts(readonly=True)

        if self.settings['gen_trigger'] == 'INT':
            self.aout.run()
        # else:
        #     self.controller.output_reset()

        info = "Whatever info you want to log"
        initialized = True
        return info, initialized

    def move_abs(self, value: DataActuator):
        """ Move the actuator to the absolute target defined by value

        Parameters
        ----------
        value: (float) value of the absolute target positioning
        """

        value = self.check_bound(value)  #if user checked bounds, the defined bounds are applied here
        self.target_value = value
        value = self.set_position_with_scaling(value)  # apply scaling if the user specified one
        setattr(self.aout, self.axis_name, value.value(self.axis_unit))
        if self.settings['gen_trigger'] == 'INT':
            self.aout.run()
        # else:
        #     self.controller.output_reset()
            # regenerates trigger, otherwise it will continue to generate on the passed settings

    def move_rel(self, value: DataActuator):
        """ Move the actuator to the relative target actuator value defined by value

        Parameters
        ----------
        value: (float) value of the relative target positioning
        """
        value = self.check_bound(self.current_position + value) - self.current_position
        self.target_value = value + self.current_position
        self.move_abs(self.target_value)

    def move_home(self):
        """Call the reference method of the controller"""
        pass

    def stop_motion(self):
        """Stop the actuator and emits move_done signal"""
        pass


if __name__ == '__main__':
    main(__file__, init=False)
