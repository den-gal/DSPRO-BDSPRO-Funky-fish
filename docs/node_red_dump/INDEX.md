# Node-RED dump index: fischertechnik Node-RED Dashboard

Generated from `flows.json` (GET /flows on http://192.168.0.5:1880, Node-RED 1.0.4).
`flows.json` is the source of truth; this file is a lossy map into it. Look nodes up by `id`.

The export is not in git. `uv run python -m datasets.fetch node_red_dump` puts it into
`datasets/external/node_red_dump/`: `flows.json`, `settings.json`, the dashboard as PDF and
eight screenshots.

## Infrastructure
- MQTT broker: 192.168.0.10:1883 (clientid Node-RED)
- OPC UA: opc.tcp://192.168.0.1:4840 (SIEMENS PLC@192.168.0.1), security NONE
- file: .node-red/pub/CSV/ConfigData.csv
- HTTP endpoint: GET /downloads (downloads)
- file in: .node-red/pub/CSV/ConfigData.csv
- exec node: `sudo date -s`

## Node type counts
function 302, OPCUA-IIoT-Response 116, comment 107, debug 101, OPCUA-IIoT-Write 101, ui_spacer 65, ui_text 61, ui_numeric 55, ui_button 47, ui_group 42, inject 37, mqtt in 31, OPCUA-IIoT-Read 25, OPCUA-IIoT-Inject 23, mqtt out 21, OPCUA-IIoT-Listener 20, tab 19, link in 12, ui_tab 8, link out 7, ui_template 6, ui_chart 5, ui_switch 5, switch 5, ui_dropdown 4, ui_ui_control 4, csv 2, status 2, http request 2, ui_toast 2, delay 2, mqtt-broker 1, ui_base 1, ui_link 1, OPCUA-IIoT-Connector 1, file 1, http in 1, http response 1, file in 1, trigger 1, rbe 1, catch 1, exec 1

## Dashboard: tabs -> groups -> widgets
URL index is the position in this list: `/ui/#!/<index>`, except that the "ft Cloud" menu link occupies index 6,
so Factory - Overview is `#!/7` and Factory - Graph is `#!/8`. Screenshots of every tab: `screenshots/`, `dashboard.pdf`.
`writes` = OPC UA node ids / MQTT topics reachable downstream of the widget, i.e. what touching it can change.
`passthru=True` means a value pushed INTO the widget by a flow is forwarded as if the user had set it.

### [0] HMI - Main  (id 1e4a1f68.4051f1, order 1)
- **group Camera view** (id 4334b06.5f5075, width 10, title shown)
  - `text` | 'timestamp Cam' | id acdbb5d4.864318 | 0x0 | format='{{msg.payload}}'
  - `template` | 'Camera view' | id 7c1c763f.cc7f18 | 10x8 | html='<img src="{{msg.payload}}" />'
- **group Factory Control via OPCUA** (id c863b9e5.ef9b6, width 10, title shown)
  - `text` | 'Version Index' | id 77392852.9180f | 4x1 | format=''
  - `text` | 'PLC:' | id 91ac22fa.9c269 | 2x1 | format='{{msg.payload}}'
  - `text` | 'HMI:' | id 23334cc2.98747c | 2x1 | format='{{msg.payload}}'
  - `text` | 'Clear HBW rack:' | id a6a48de6.18e81 | 6x1 | format=''
  - `button` | 'CLEAR' | id d9e572a3.d32ab | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Clean_Rack_HBW"']
  - `text` | 'Fill HBW rack (during 60s after PLC startup):' | id f98e38db.0edc28 | 6x1 | format=''
  - `button` | 'FILL' | id da542dde.d6dfd8 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Fill_Rack_HBW"']
  - `text` | 'Move to park position:' | id a48fffd3.d71658 | 6x1 | format=''
  - `button` | 'PARKING' | id 66b106c6.d97458 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Park_Position"']
  - `text` | 'Acknowledge Errors:' | id 62f72ee6.8ab928 | 6x1 | format=''
  - `button` | 'ACK' | id 220cbc3c.02615c | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_AcknowledgeButton"']
  - `text` | 'Restart OPCUA/MQTT Interface' | id 6e0239de.d05058 | 6x1 | format=''
  - `button` | 'RESTART' | id 95ff8b30.0a897 | 2x1 | topic='Signal1' | passthru=False | payload='true'
- **group HBW View** (id 82956c45.28a928, width 10, title shown)
  - `text` | '1' | id 65dfcb6.79622b4 | 3x1 | format='{{msg.payload}}'
  - `text` | '2' | id 681e6d80.9416dc | 3x1 | format='{{msg.payload}}'
  - `text` | '3' | id a1692660.369e8 | 3x1 | format='{{msg.payload}}'
  - `text` | 'A' | id 361f7395.bf1354 | 1x1 | format='{{msg.payload}}'
  - `button` | '{{payload.label}}' | id b76fdee.dc44d2 | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id 77c361a.48ce5a | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id 4d16f76f.48f3b8 | 3x1 | passthru=False | payload=''
  - `text` | 'B' | id 13fdf4e8.0e7a03 | 1x1 | format='{{msg.payload}}'
  - `button` | '{{payload.label}}' | id fa1f6852.2a682 | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id 961ce14f.afb18 | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id b6a6d9dc.21db88 | 3x1 | passthru=False | payload=''
  - `text` | 'C' | id 192d536d.d913ed | 1x1 | format='{{msg.payload}}'
  - `button` | '{{payload.label}}' | id 13482650.5cc49a | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id c1ec6eed.6c4ee8 | 3x1 | passthru=False | payload=''
  - `button` | '{{payload.label}}' | id 85939166.c57078 | 3x1 | passthru=False | payload=''

### [1] HMI - HBW Positions  (id a3ba7fbb.8f5ce8, order 3)
- **group HBW** (id 7f600873.485d1, width 9, title shown)
  - `template` | 'Status Picture VGR' | id bc1b61a8.b70418 | 9x7 | html='<!--<div style="background: url(http://192.168.0.5:1880/images/VGR_1.png) center/contain no-repeat; height: 400px; position: relative"> --> <div style="background: {{msg.url}}; height: 400px; posit...'
- **group move to Position** (id 9608e0f4.098128, width 6, title shown)
  - `switch` | 'Activate pos. move' | id 24ccb90.36b3948 | 6x1 | passthru=True
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"', 'ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"']
  - `dropdown` | 'HBW Positions:' | id 9295eebb.3b604 | 6x1 | topic='HBW_position_no' | passthru=True | options=[('Select position', 0), ('Belt', 21), ('Rack A1', 22), ('Rack B2', 23), ('Rack C3', 24)]
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"', 'ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"']
  - `text` | 'Pos. value horizontal:' | id f1d9f14.016979 | 6x1 | format='{{msg.payload.act_pos_horizontal}}'
  - `text` | 'Pos. value vertical:' | id 947fb27e.725c2 | 6x1 | format='{{msg.payload.act_pos_vertical}}'
  - `text` | 'Start positioning:' | id fbaa4cd3.d064e8 | 3x1 | format=''
  - `button` | 'START' | id 8457eeb5.c62358 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Start_Positioning"']
  - `text` | 'Final positioning:' | id b02c4a3e.1d553 | 3x1 | format=''
  - `button` | 'FINAL' | id 4034ffcc.837cb | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Final_Positioning"']
  - `text` | 'Start offset:' | id 46a3fcd4.1a442c | 3x1 | format=''
  - `button` | 'OFFSET' | id 9d584f86.b6b758 | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Start_Offset"']
  - `text` | 'Home positioning:' | id 945e6945.5edfa | 3x1 | format=''
  - `button` | 'HOME' | id 451fb4c2.48777c | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Home_Positioning"']
- **group Position Belt** (id a3007d55.6b202, width 9, title shown)
  - `numeric` | 'horizontal:' | id e4f60edf.43afd | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosBelt_Horizontal"']
  - `numeric` | 'vertical:' | id fa6cdea2.08b458 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosBelt_Vertical"']
  - `numeric` | 'vertical Offset:' | id 72a09b6a.17c51c | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_Offset_Pos_Belt_Vertical"']
- **group Position Rack** (id 473e26bd.22581, width 9, title shown)
  - `numeric` | 'vertical Offset:' | id 20f69031.d3694 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_Offset_Pos_Rack_Vertical"']
- **group Position Rack Row A** (id ea4864b0.48b81, width 9, title shown)
  - `numeric` | 'A1 horizontal:' | id ac5cfa02.41e0a8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_A1_Horizontal"']
  - `numeric` | 'A1 vertical:' | id a372a3ff.11256 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_A1_Vertical"']
- **group Position Rack Row B** (id 6e361096.7da8e8, width 9, title shown)
  - `numeric` | 'B2 horizontal:' | id 90d6cad9.6e2f2 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_B2_Horizontal"']
  - `numeric` | 'B2 vertical:' | id 956b93ff.90aad8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_B2_Vertical"']
- **group Position Rack Row C** (id 9d24bd1.772d74, width 9, title shown)
  - `numeric` | 'C3 horizontal:' | id 9a6ef164.790a5 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_C3_Horizontal"']
  - `numeric` | 'C3 vertical:' | id 36424d3f.1e7422 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_PosRack_C3_Vertical"']

### [2] HMI - VGR Positions  (id 8ab9db0e.d06c28, order 4)
- **group VGR** (id 8cacc4a1.8c2a2, width 9, title shown)
  - `template` | 'Status Picture VGR' | id ee1590af.545c7 | 9x7 | html='<!--<div style="background: url(http://192.168.0.5:1880/images/VGR_1.png) center/contain no-repeat; height: 400px; position: relative"> --> <div style="background: {{msg.url}}; height: 400px; posit...'
- **group move to Position** (id 2f117237.36aff6, width 6, title shown)
  - `switch` | 'Activate pos. move' | id 5a2d21fb.9cf6a8 | 6x1 | passthru=True
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"', 'ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"']
  - `dropdown` | 'VGR Positions:' | id ac25230.dd2c9e | 6x1 | topic='VGR_Position_no' | passthru=True | options=[('Select position', 0), ('Color Reader', 41), ('DSI collect', 42), ('DSI discard', 43), ('DSO collect', 44), ('DSO discard', 45), ('HBW collect', 46), ('HBW discard', 47), ('MPO', 48), ('NFC', 49), ('NiO', 50), ('SLD blue', 51), ('SLD red', 52), ('SLD white', 53)]
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"']
  - `text` | 'Pos. value horizontal:' | id 5b90e7b1.4e993 | 6x1 | format='{{msg.payload.act_pos_horizontal}}'
  - `text` | 'Pos. value vertical:' | id ccc59dc2.96367 | 6x1 | format='{{msg.payload.act_pos_vertical}}'
  - `text` | 'Pos. value rotation:' | id 2903299d.ff97d6 | 6x1 | format='{{msg.payload.act_pos_rotate}}'
  - `text` | 'Start positioning:' | id 6fc831c2.e6ddb | 3x1 | format=''
  - `button` | 'Start' | id 3902d474.a31b04 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Start_Positioning"']
  - `text` | 'Final positioning:' | id d410e23b.6fb178 | 3x1 | format=''
  - `button` | 'Final' | id e75b0f38.83bc58 | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Final_Positioning"']
  - `text` | 'Home positioning:' | id 2788f23f.05cf66 | 3x1 | format=''
  - `button` | 'HOME' | id 53314054.a909c | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Home_Positioning"']
- **group Position Color Reader** (id 9fd654b1.4a21b, width 9, title shown)
  - `numeric` | 'horizontal:' | id 17bddab6.10d3ad | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_Color_horizontal"']
  - `numeric` | 'vertical:' | id 200e1f63.7cf2a8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_Color_vertical"']
  - `numeric` | 'rotate:' | id e1522b32.d0edf8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_Color_rotate"']
- **group Position DSI** (id 45b2e95e.e9c128, width 9, title shown)
  - `numeric` | 'horizontal:' | id 9dd6c0cc.904ef8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSI_horizontal"']
  - `numeric` | 'vertical Collect:' | id a0947f48.3fa6c | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSI_Collect_vertical"']
  - `numeric` | 'vertical Discard:' | id 33b1cac3.2e722e | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSI_Discard_vertical"']
  - `numeric` | 'rotate:' | id 693540e8.345de | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSI_rotate"']
  - `numeric` | 'vertical Offset:' | id e9314c87.c23e4 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Offset_Pos_DSI_NFC_vertical"']
- **group Position DSO** (id b2b71f4e.623de8, width 9, title shown)
  - `numeric` | 'horizontal:' | id 4d21f945.03ee6 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSO_horizontal"']
  - `numeric` | 'vertical Collect:' | id 41e489e7.e785a | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSO_Collect_vertical"']
  - `numeric` | 'vertical Discard:' | id 5182428c.b78d6c | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSO_Discard_vertical"']
  - `numeric` | 'rotate:' | id 7a382885.2cee78 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_DSO_rotate"']
  - `numeric` | 'vertical Offset:' | id ed9a4b7c.1d4d7 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Offset_Pos_DSO_vertical"']
- **group Position HBW** (id 5353e4b6.26835c, width 9, title shown)
  - `numeric` | 'horizontal:' | id 4a6ed881.5fc1a8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_HBW_horizontal"']
  - `numeric` | 'vertical Collect:' | id 57f22339.c700cc | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_HBW_Collect_vertical"']
  - `numeric` | 'vertical Discard:' | id cbd08044.ae4ed | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_HBW_Discard_vertical"']
  - `numeric` | 'rotate:' | id cef08d22.d4373 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_HBW_rotate"']
  - `numeric` | 'vertical Offset:' | id e3793fd0.41e8d8 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_vertical"']
  - `numeric` | 'horizontal Offset:' | id a4e19aec.6ea288 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_horizontal"']
- **group Position MPO** (id b38d78a9.9c40e, width 9, title shown)
  - `numeric` | 'horizontal:' | id 55f07ba1.c6a6a4 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_MPO_horizontal"']
  - `numeric` | 'vertical:' | id 3f0b80fb.5b5fd | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_MPO_vertical"']
  - `numeric` | 'rotate:' | id bb8e6b3f.fc2cc8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_MPO_rotate"']
  - `numeric` | 'vertical Offset:' | id 1f88cf38.c28061 | 9x1 | passthru=True | range=-8000..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Offset_Pos_MPO_vertical"']
- **group Position NFC** (id 8505f695.7df0c8, width 9, title shown)
  - `numeric` | 'horizontal:' | id 559af1f6.41cce | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NFC_horizontal"']
  - `numeric` | 'vertical:' | id 9d86730a.d6679 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NFC_vertical"']
  - `numeric` | 'rotate:' | id 46047037.c36b48 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NFC_rotate"']
- **group Position NiO** (id 6357a333.f0fea4, width 9, title shown)
  - `numeric` | 'horizontal:' | id 502a24ae.17f714 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NiO_horizontal"']
  - `numeric` | 'vertical:' | id 712ccd2b.c1b89c | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NiO_vertical"']
  - `numeric` | 'rotate:' | id d5a120dd.4dd568 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_NiO_rotate"']
- **group Position SLD** (id afaa8b63.c29268, width 9, title shown)
  - `numeric` | 'horizontal blue:' | id d55328c.40529d8 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_horizontal"']
  - `numeric` | 'vertical blue:' | id 64f54be8.8fc4b4 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_vertical"']
  - `numeric` | 'rotate blue:' | id 1df495af.c4cd0a | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_rotate"']
  - `numeric` | 'horizontal red:' | id 6e51b3c6.e57984 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_horizontal"']
  - `numeric` | 'vertical red:' | id 394ded76.8a5f4a | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_vertical"']
  - `numeric` | 'rotate red:' | id 6bcd9f12.404788 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_rotate"']
  - `numeric` | 'horizontal white:' | id 81b28d61.7da558 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_White_horizontal"']
  - `numeric` | 'vertical white:' | id 3205dbac.b651cc | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_White_vertical"']
  - `numeric` | 'rotate white:' | id 600bcf5c.d8b608 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_VGR"."di_Pos_SLD_White_rotate"']

### [3] HMI - SSC Positions  (id 41be4504.78be34, order 5)
- **group SSC** (id 21394b3d.7fa8b4, width 9, title shown)
  - `template` | 'Status Picture SSC' | id 6f7c4a26.3e6a2c | 9x7 | html='<!--<div style="background: url(http://192.168.0.5:1880/images/VGR_1.png) center/contain no-repeat; height: 400px; position: relative"> --> <div style="background: {{msg.url}}; height: 400px; posit...'
- **group move to position** (id d418765.9bb9f88, width 6, title shown)
  - `switch` | 'Activate pos. move' | id 7272cf1b.9cd6c | 6x1 | passthru=True
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"', 'ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"']
  - `dropdown` | 'SSC Positions:' | id 9492869b.670f5 | 6x1 | topic='SSC_position_no' | passthru=True | options=[('Select position', 0), ('Center', 1), ('HBW', 2)]
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Pos_Selection"']
  - `text` | 'Pos. value horizontal:' | id 9b54a5d.e075bd8 | 6x1 | format='{{msg.payload.act_pos_horizontal}}'
  - `text` | 'Pos. value vertical:' | id 268bd0e2.9462d8 | 6x1 | format='{{msg.payload.act_pos_vertical}}'
  - `text` | 'Start positioning:' | id fd0e3ad4.7f859 | 3x1 | format=''
  - `button` | 'Start' | id b2de1e22.6c4bc | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Start_Positioning"']
  - `text` | 'Home positioning:' | id c34dbd09.f2df48 | 3x1 | format=''
  - `button` | 'Home' | id ddc9646c.ad8e4 | 2x1 | topic='Signal2' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Home_Positioning"']
- **group Position Centre** (id b07ee037.6d618, width 9, title shown)
  - `numeric` | 'horizontal:' | id 38e4e946.bfc026 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_SSC"."di_Pos_Centre_Horizontal"']
  - `numeric` | 'vertical:' | id 6c2884a2.e2ce8c | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_SSC"."di_Pos_Centre_Vertical"']
- **group Position HBW** (id 7a5f99d9.a1dfe, width 9, title shown)
  - `numeric` | 'horizontal:' | id d874b451.615718 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_SSC"."di_Pos_HBW_Horizontal"']
  - `numeric` | 'vertical:' | id 3afaff66.c18f98 | 9x1 | passthru=True | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_SSC"."di_Pos_HBW_Vertical"']

### [4] HMI - Calibration  (id 8600dc5f.358488, order 6)
- **group Color sensor calibration** (id 4dd8e20b.5429ac, width 9, title shown)
  - `switch` | 'Calibrate color sensor' | id ac345810.bf1ec8 | 9x1 | passthru=True
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Color_Sensor_Calibration"']
  - `dropdown` | 'Sensor selection:' | id 753a0d68.64687c | 9x1 | topic='Color_Calibration_Sensor_no' | passthru=False | options=[('Select sensor', 0), ('DSI', 1), ('SLD', 2)]
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Color_Sensor_Selection"']
  - `text` | 'Color sensor actual value:' | id f5eb975.0f8efe8 | 9x1 | format='{{msg.payload.OUT_w_Actual_ColorValue}}'
  - `text` | 'Color value white:' | id c8bcfa0c.6312a8 | 9x1 | format='{{msg.payload.OUT_w_Calib_ColorValue_White}}'
  - `text` | 'Color value red:' | id db0fa8a6.088158 | 9x1 | format='{{msg.payload.OUT_w_Calib_ColorValue_Red}}'
  - `text` | 'Color value blue:' | id eee817a7.0958a | 9x1 | format='{{msg.payload.OUT_w_Calib_ColorValue_Blue}}'
  - `text` | 'Set calibration value:' | id 32c6df9e.c32dc | 3x1 | format=''
  - `button` | 'WHITE' | id d00261eb.c343b8 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_White"']
  - `button` | 'RED' | id c562c78a.eba3e | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_Red"']
  - `button` | 'BLUE' | id 45f9ab9d.f0bb04 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_Blue"']
  - `text` | 'Threshold white-red' | id a99bd513.d45fe8 | 9x1 | format='{{msg.payload.OUT_w_Threshold_White_Red}}'
  - `text` | 'Threshold red-blue' | id 5d4797f3.9f3d38 | 9x1 | format='{{msg.payload.OUT_w_Threshold_Red_Blue}}'
  - `text` | 'Calculate threshold:' | id 55d8536f.062084 | 5x1 | format=''
  - `button` | 'CALCULATE' | id bf82dc14.b5c5 | 3x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Calculate_Value_Color"']
- **group Color Sensor DSI - act. values** (id 6144f93c.58106, width 9, title shown)
  - `text` | 'threshold val. white-red:' | id eaab5c2f.0e4bb8 | 9x1 | format='{{msg.payload.OUT_DSI_w_Threshold_White_Red}}'
  - `text` | 'threshold val. red-blue:' | id ef90ddb7.c55ec | 9x1 | format='{{msg.payload.OUT_DSI_w_Threshold_Red_Blue}}'
- **group Color Sensor SLD - act. values** (id 4e1ad0e2.f207f8, width 9, title shown)
  - `text` | 'threshold val. white-red:' | id e23952ea.f81f5 | 9x1 | format='{{msg.payload.OUT_SLD_w_Threshold_White_Red}}'
  - `text` | 'threshold val. red-blue:' | id b41ff461.3acb88 | 9x1 | format='{{msg.payload.OUT_SLD_w_Threshold_Red_Blue}}'
- **group SLD push out counter** (id 9a003a94.59357, width 9, title shown)
  - `switch` | 'Calibrate push out' | id 307102f8.b2f8ae | 9x1 | passthru=True
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Counter_Value_Calibration"']
  - `numeric` | 'pushout val. white:' | id 8417baa2.b5b3a | 9x1 | passthru=False | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Calib_CounterValue_White"']
  - `numeric` | 'pushout val. red:' | id 4280e7e1.c6d68 | 9x1 | passthru=False | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Red"']
  - `numeric` | 'pushout val. blue:' | id bf865603.79cba8 | 9x1 | passthru=False | range=0..8000 step=1
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Blue"']
  - `text` | 'Set calibration value:' | id 51d380d3.743858 | 6x1 | format=''
  - `button` | 'SET' | id df3c0ad7.6c78e8 | 2x1 | topic='Signal1' | passthru=False | payload='true'
    - writes: OPC UA ['ns=3;s="gtyp_Setup"."x_Set_CounterValues"']
- **group SLD push out counter - act. values** (id 68fd9c4b.55b26c, width 9, title shown)
  - `text` | 'pushout val. white:' | id 3c7a583d.2ea25 | 9x1 | format='{{msg.payload.OUT_act_i_Calib_CounterValue_White}}'
  - `text` | 'pushout val. red:' | id cea227c2.aaa878 | 9x1 | format='{{msg.payload.OUT_act_i_Calib_CounterValue_Red}}'
  - `text` | 'pushout val. blue:' | id abe4ade2.ffeb6 | 9x1 | format='{{msg.payload.OUT_act_i_Calib_CounterValue_Blue}}'

### [5] HMI - Config Data  (id f568aa06.b25238, order 7)
- **group Save Data** (id 6bec7372.842fa4, width 6, title shown)
  - `text` | 'save Config Data to file' | id fe4ab5c6.81748 | 4x1 | format='{{msg.payload}}'
  - `button` | '' | id b60a93ea.ccf63 | 2x1 | passthru=False | payload=''
  - `template` | '' | id bbbc5437.d371c8 | 6x1 | html='<div ng-bind-html="msg.payload"></div> <a style="color: black; font-weight: bold; text-align: right" href="http://192.168.0.5:1880/CSV/ConfigData.csv">Download ConfigData.csv</a>'
- **group Load Data** (id b5a8ed55.950378, width 6, title shown)
  - `text` | 'load Config Data to PLC' | id 49fe7d18.d314e4 | 4x1 | format='{{msg.payload}}'
  - `button` | '' | id 48f5d20e.17e504 | 2x1 | passthru=False | payload=''
    - writes: OPC UA ['ns=3;s="gtyp_HBW"."di_Offset_Pos_Belt_Vertical"', 'ns=3;s="gtyp_HBW"."di_Offset_Pos_Rack_Vertical"', 'ns=3;s="gtyp_HBW"."di_PosBelt_Horizontal"', 'ns=3;s="gtyp_HBW"."di_PosBelt_Vertical"', 'ns=3;s="gtyp_HBW"."di_PosRack_A1_Horizontal"', 'ns=3;s="gtyp_HBW"."di_PosRack_A1_Vertical"', 'ns=3;s="gtyp_HBW"."di_PosRack_B2_Horizontal"', 'ns=3;s="gtyp_HBW"."di_PosRack_B2_Vertical"', 'ns=3;s="gtyp_HBW"...
- **group Time synchronisation** (id 6e028e50.5ccb, width 7, title shown)

### [6] Factory - Overview  (id 127b3360.4e5a15, order 9)
- **group Camera** (id 4ca4e42e.6fa77c, width 8, title shown)
  - `text` | 'timestamp Cam' | id a9519cc0.fff178 | 0x0 | format='{{msg.payload}}'
  - `template` | 'Camera view' | id 66a2d434.06c7fc | 8x6 | html='<img src="{{msg.payload}}" />'
  - `text` | 'TXT' | id 81a82c20.17def | 0x0 | format='{{msg.payload}}'
  - `text` | 'PLC' | id b5eb2e56.b711a | 0x0 | format='{{msg.payload}}'
  - `text` | 'Raspi' | id ffef1b08.d6e188 | 0x0 | format='{{msg.payload}}'
- **group Camera Control** (id 81f41a6c.c5594, width 8, title shown)
  - `button` | '<' | id 349e9c79.f30684 | 2x1 | passthru=True | payload='{"cmd":"relmove_left","degree":10}'
    - writes: MQTT ['o/ptu']
  - `button` | '>' | id 7ebd653f.697084 | 2x1 | passthru=True | payload='{"cmd":"relmove_right","degree":10}'
    - writes: MQTT ['o/ptu']
  - `button` | 'v' | id c02a536e.81e71 | 2x1 | passthru=True | payload='{"cmd":"relmove_down","degree":10}'
    - writes: MQTT ['o/ptu']
  - `button` | '^' | id 3c901c9d.232864 | 2x1 | passthru=True | payload='{"cmd":"relmove_up","degree":10}'
    - writes: MQTT ['o/ptu']
  - `button` | '<<' | id 754b68cf.41636 | 2x1 | passthru=True | payload='{"cmd":"start_pan"}'
    - writes: MQTT ['o/ptu']
  - `button` | '>>' | id 8f710ff9.ab3b88 | 2x1 | passthru=True | payload='{"cmd":"end_pan"}'
    - writes: MQTT ['o/ptu']
  - `button` | 'vv' | id dfe8bed5.a96b | 2x1 | passthru=True | payload='{"cmd":"start_tilt"}'
    - writes: MQTT ['o/ptu']
  - `button` | '^^' | id 58365993.d8ec | 2x1 | passthru=True | payload='{"cmd":"end_tilt"}'
    - writes: MQTT ['o/ptu']
  - `button` | 'HOME' | id 764d96a5.3d45b8 | 2x1 | passthru=True | payload='{"cmd":"home"}'
    - writes: MQTT ['o/ptu']
  - `button` | 'STOP' | id 38b8c579.959692 | 2x1 | passthru=True | payload='{"cmd":"stop"}'
    - writes: MQTT ['o/ptu']
- **group Monitoring - Sensors** (id a811398d.c6fe18, width 8, title shown)
  - `text` | 'timestamp BME680' | id 84101a2.3b1f068 | 0x0 | format='{{msg.payload}}'
  - `text` | 'temperature' | id 579fb2b0.826a04 | 0x0 | format='{{msg.payload}} \xb0C'
  - `text` | 'humidity' | id 46cf4486.b43974 | 0x0 | format='{{msg.payload}} % r.H.'
  - `text` | 'pressure' | id 966b2b37.9ab568 | 0x0 | format='{{msg.payload}} hPa'
  - `text` | 'air quality' | id 14a737a4.122f48 | 0x0 | format='{{msg.payload}}'
  - `text` | 'air quality accuracy' | id c820432.85c4fc | 0x0 | format='{{msg.payload}}'
  - `text` | 'timestamp LDR' | id 50949e8e.b064a8 | 0x0 | format='{{msg.payload}}'
  - `text` | 'brightness' | id 6181e4a2.8b2d04 | 0x0 | format='{{msg.payload}} %'
- **group Order** (id eb3550b8.f56fd, width 8, title shown)
  - `button` | 'WHITE' | id 469d615e.63a76 | 2x1 | topic='f/o/order' | passthru=True | payload='{"type":"WHITE"}'
    - writes: MQTT ['f/o/order']
  - `button` | 'RED' | id 109d9f5f.bb1af1 | 2x1 | topic='f/o/order' | passthru=True | payload='{"type":"RED"}'
    - writes: MQTT ['f/o/order']
  - `button` | 'BLUE' | id 9b4ede65.80119 | 2x1 | topic='f/o/order' | passthru=True | payload='{"type":"BLUE"}'
    - writes: MQTT ['f/o/order']
- **group Factory Control** (id 6bb8ca6d.ccfd2c, width 8, title shown)
  - `button` | 'NFC READ' | id 3e75fdbc.f401a2 | 2x1 | topic='f/o/nfc/ds' | passthru=True | payload='{"cmd":"read"}'
    - writes: MQTT ['f/o/nfc/ds']
  - `button` | 'NFC READ_UID' | id 8ddf48ed.db195 | 2x1 | topic='f/o/nfc/ds' | passthru=True | payload='{"cmd":"read_uid"}'
    - writes: MQTT ['f/o/nfc/ds']
  - `button` | 'NFC DELETE' | id de9a4d5.6dba8b | 2x1 | topic='f/o/nfc/ds' | passthru=True | payload='{"cmd":"delete"}'
    - writes: MQTT ['f/o/nfc/ds']
  - `button` | 'ACK' | id 3b462ce1.1fc3bc | 2x1 | topic='f/o/state/ack' | passthru=True | payload='{}'
    - writes: MQTT ['f/o/state/ack']

### [7] Factory - Graph  (id 7123cfb3.70e918, order 10)
- **group Monitoring - Brightness** (id 3f05f1d2.27c6d6, width 14, title shown)
  - `chart` | 'Brightness Graph' | id bbbb8d6e.1c7728 | 0x0
- **group Monitoring - Temperature** (id 7a04da17.be3684, width 14, title shown)
  - `chart` | 'Temperature Graph' | id b0bccee6.26251 | 0x0
- **group Monitoring - Humidity** (id 3ff02105.92e276, width 14, title shown)
  - `chart` | 'Humidity Graph' | id 95db81b0.49d48 | 0x0
- **group Monitoring - Pressure** (id d8977677.16e66, width 14, title shown)
  - `chart` | 'Pressure Graph' | id 1e948a44.85511e | 0x0
- **group Monitoring - Air Quality** (id 21e46307.e38724, width 14, title shown)
  - `chart` | 'Air Quality Graph' | id 3b21cfb.7b73e3 | 0x0

## Dashboard connect / tab-change side effects (ui_control nodes)
A `ui_control` node with events=all fires on every browser connect, disconnect and tab change.
- id 44c77f1e.2f8328 on flow 'HMI - run VGR axis': downstream nothing
- id e65573b7.f70738 on flow 'HMI - run HBW axis': downstream {'OPCUA-IIoT-Response': 7, 'function': 13, 'link in': 4, 'ui_switch': 3, 'OPCUA-IIoT-Write': 6, 'ui_ui_control': 2, 'link out': 2, 'ui_dropdown': 3, 'OPCUA-IIoT-Read': 1}
  - NOT read-only: reaches OPC UA writes; node ids involved: ['ns=3;s="gtyp_Setup"."i_Pos_Selection"', 'ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"']
- id bf879f3c.63c1c8 on flow 'HMI - run SSC (camera) axis': downstream nothing
- id 826abcac.f40078 on flow 'HMI - Calibration color sensor': downstream nothing

## Flow tabs (editor)
### MQTT - pub  (id 9f657cfc.c7c8a8)
types: debug 48, function 28, mqtt in 21, ui_text 9, ui_chart 5, comment 1, ui_template 1
mqtt in: ['f/i/nfc/ds', 'f/i/order', 'f/i/state/dsi', 'f/i/state/dso', 'f/i/state/hbw', 'f/i/state/mpo', 'f/i/state/sld', 'f/i/state/vgr', 'f/i/stock', 'fl/hbw/ack', 'fl/i/nfc/ds', 'fl/mpo/ack', 'fl/sld/ack', 'fl/ssc/joy', 'fl/vgr/do', 'i/alert', 'i/bme680', 'i/broadcast', 'i/cam', 'i/ldr', 'i/ptu/pos']
- comment: https://github.com/fischertechnik/txt_training_factory/blob/master/TxtSmartFactoryLib/doc/MqttInterface.md

### MQTT - sub  (id ac6244e8.d50e1)
types: ui_button 17, inject 17, function 7, debug 4, mqtt out 4, comment 1, switch 1
mqtt out: ['f/o/nfc/ds', 'f/o/order', 'f/o/state/ack', 'o/ptu']
- comment: https://github.com/fischertechnik/txt_training_factory/blob/master/TxtSmartFactoryLib/doc/MqttInterface.md

### MQTT - conf  (id 87526827.008ad8)
types: function 5, mqtt out 3, inject 3, debug 3, switch 2, comment 1, status 1
mqtt out: ['c/bme680', 'c/cam', 'c/ldr']
- comment: https://github.com/fischertechnik/txt_training_factory/blob/master/TxtSmartFactoryLib/doc/MqttInterface.md

### Interface Dashboard  (id d8972c0.715b4d8)
types: function 21, comment 18, debug 8, OPCUA-IIoT-Write 7, OPCUA-IIoT-Listener 7, mqtt out 7, OPCUA-IIoT-Inject 7, OPCUA-IIoT-Read 7, OPCUA-IIoT-Response 7, inject 6, mqtt in 1
mqtt in: ['f/o/state/ack']
mqtt out: ['f/i/alert', 'f/i/state/dsi', 'f/i/state/dso', 'f/i/state/hbw', 'f/i/state/mpo', 'f/i/state/sld', 'f/i/state/vgr']
opc ua node ids (48): `ns=3;s="gtyp_Interface_Dashboard"."Publish"."ldt_AcknowledgeButton"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."AlertMessage"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."AlertMessage"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."AlertMessage"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."AlertMessage"."s_data"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."AlertMessage"."s_id"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSI"."x_active"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_DSO"."x_active"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_HBW"."x_active"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_MPO"."x_active"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_SLD"."x_active"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."i_code"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."s_description"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."s_station"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."s_target"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_VGR"."x_active"`
- comment: Publish
- comment: Dashboard Ack. Button from MQTT
- comment: Subscribe
- comment: Alert Message - from OPC UA to MQTT
- comment: State DSI - actual values to MQTT
- comment: State DSO - actual values to MQTT
- comment: State HBW - actual values to MQTT
- comment: State MPO - actual values to MQTT
- comment: State SLD - actual values to MQTT
- comment: State VGR - actual values to MQTT
- comment: Alert Message - normally coming from TXT not OPC UA?
- comment: Trigger state DSI
- comment: Trigger state DSO
- comment: Trigger state HBW
- comment: Trigger state MPO
- comment: Trigger state SLD
- comment: Trigger state VGR
- comment: End

### TXT Data  (id 1bbb875f.799c41)
types: mqtt in 3, function 3, OPCUA-IIoT-Write 3, OPCUA-IIoT-Response 3, debug 3, comment 2
mqtt in: ['i/bme680', 'i/cam', 'i/ldr']
opc ua node ids (14): `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."BrightnessSensor"."i_ldr"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."BrightnessSensor"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."BrightnessSensor"."r_br"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."CameraPicture"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."CameraPicture"."s_data"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."di_gr"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."i_aq"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."i_iaq"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."r_h"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."r_p"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."r_rh"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."r_rt"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."EnvironmentSensor"."r_t"`
- comment: Sensor Signals from TXT
- comment: End

### Pan Tilt Unit  (id b973f4d9.d701f8)
types: comment 6, function 4, OPCUA-IIoT-Write 2, OPCUA-IIoT-Response 2, debug 2, mqtt in 1, mqtt out 1, OPCUA-IIoT-Inject 1, OPCUA-IIoT-Listener 1, OPCUA-IIoT-Read 1, inject 1
mqtt in: ['o/ptu']
mqtt out: ['i/ptu/pos']
opc ua node ids (7): `ns=3;s="gtyp_Interface_Dashboard"."Publish"."PosPanTiltUnit"."i_degree"`, `ns=3;s="gtyp_Interface_Dashboard"."Publish"."PosPanTiltUnit"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Publish"."PosPanTiltUnit"."s_cmd"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."PosPanTiltUnit"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."PosPanTiltUnit"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."PosPanTiltUnit"."r_pan"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."PosPanTiltUnit"."r_tilt"`
- comment: Publish
- comment: pan/tilt unit - control actions from MQTT
- comment: pan/tilt unit - actual values to MQTT
- comment: Trigger state pto
- comment: Subscribe
- comment: End

### NFC Reader  (id 4c072751.507d3)
types: comment 8, function 6, debug 4, OPCUA-IIoT-Response 4, OPCUA-IIoT-Write 3, mqtt in 2, mqtt out 2, OPCUA-IIoT-Inject 1, OPCUA-IIoT-Listener 1, OPCUA-IIoT-Read 1, inject 1, switch 1
mqtt in: ['f/o/nfc/ds', 'fl/i/nfc/ds']
mqtt out: ['f/i/nfc/ds', 'fl/o/nfc/ds']
opc ua node ids (14): `ns=3;s="gtyp_Interface_Dashboard"."Publish"."ActionButtonNFCModule"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Publish"."ActionButtonNFCModule"."s_cmd"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."History"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."Workpiece"."s_id"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."Workpiece"."s_state"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."Workpiece"."s_type"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."ldt_ts"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_TXT_Controler"."Publish"."ActionButtonNFCModule"."s_cmd"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Subscribe"."State_NFC_Device"."History"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Subscribe"."State_NFC_Device"."Workpiece"."s_id"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Subscribe"."State_NFC_Device"."Workpiece"."s_state"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Subscribe"."State_NFC_Device"."Workpiece"."s_type"`, `ns=3;s="gtyp_Interface_TXT_Controler"."Subscribe"."State_NFC_Device"."ldt_ts"`
- comment: NFC reader - control actions from MQTT
- comment: PLC Subscribe
- comment: NFC reader - deliver read values from MQTT to OPC UA
- comment: NFC Reader actions from PLC
- comment: Trigger PLC NFC action
- comment: PLC Publish
- comment: End
- comment: NFC "local in" refreshes cloud dashboard

### Order/Stock HBW  (id f27e9a4.d7269e8)
types: comment 9, function 8, debug 6, inject 3, OPCUA-IIoT-Write 3, OPCUA-IIoT-Response 3, mqtt out 2, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Listener 2, OPCUA-IIoT-Read 2, mqtt in 1, link out 1
mqtt in: ['f/o/order']
mqtt out: ['f/i/order', 'f/i/stock']
opc ua node ids (10): `ns=3;s="gtyp_Interface_Dashboard"."Publish"."OrderWorkpieceButton"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Publish"."OrderWorkpieceButton"."s_type"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_Order"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_Order"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_Order"."s_state"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."State_Order"."s_type"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."Stock_HBW"."StockItem"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."Stock_HBW"."ldt_ts"`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."Stock_HBW"."ldt_ts"", "`, `ns=3;s="gtyp_Interface_Dashboard"."Subscribe"."Stock_HBW"."s_location"`
- comment: Stock HBW - actual values to MQTT
- comment: Trigger HBW stock action
- comment: Subscribe
- comment: End
- comment: Publish
- comment: Order Workpiece - control actions from MQTT
- comment: State Order - actual values to MQTT
- comment: Subscribe
- comment: Trigger state Order

### HMI - Main  (id cc38a811.11de2)
types: function 26, ui_text 15, ui_button 14, comment 10, OPCUA-IIoT-Response 6, debug 5, OPCUA-IIoT-Write 4, inject 3, http request 2, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Listener 2, OPCUA-IIoT-Read 2, ui_template 1, mqtt in 1, status 1, trigger 1, ui_toast 1, rbe 1, switch 1
mqtt in: ['i/cam']
opc ua node ids (9): `ns=3;s="gtyp_HBW"."Rack_Workpiece"`, `ns=3;s="gtyp_HBW"."Rack_Workpiece"", "`, `ns=3;s="gtyp_Setup"."r_Version_SPS"`, `ns=3;s="gtyp_Setup"."x_AcknowledgeButton"`, `ns=3;s="gtyp_Setup"."x_Clean_Rack_HBW"`, `ns=3;s="gtyp_Setup"."x_Fill_Rack_HBW"`, `ns=3;s="gtyp_Setup"."x_Park_Position"`, `ns=3;s="gtyp_Setup"."x_Start_TON_Fill_HBW"`, `ns=3;s="gtyp_Setup"."x_Start_TON_Fill_HBW"", "`
- comment: Camera view HMI - Main
- comment: Clear HBW Rack
- comment: Restart Flows when OPC UA connection is lost
- comment: HBW View
- comment: Acknowledge Errors
- comment: Restart OPCUA/MQTT Interface
- comment: End
- comment: Move to Park Position
- comment: Fill HBW Rack
- comment: Check if Fill is allowed

### HMI - HBW Positions  (id 40d33793.7558d8)
types: function 29, OPCUA-IIoT-Response 12, OPCUA-IIoT-Write 10, ui_numeric 10, comment 8, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Read 2, link in 2, OPCUA-IIoT-Listener 1, link out 1, ui_template 1, debug 1, inject 1
opc ua node ids (22): `ns=3;s="gtyp_HBW"."Horizontal_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_HBW"."Horizontal_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_HBW"."Horizontal_Axis"."di_Target_Position"`, `ns=3;s="gtyp_HBW"."Horizontal_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_HBW"."Horizontal_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_HBW"."Horizontal_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."di_Target_Position"`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_HBW"."Vertical_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_HBW"."di_Offset_Pos_Belt_Vertical"`, `ns=3;s="gtyp_HBW"."di_Offset_Pos_Rack_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosBelt_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosBelt_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_A1_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_A1_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_B2_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_B2_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_C3_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_C3_Vertical"`
- comment: HMI - Picture Box
- comment: read real values from PLC
- comment: HMI - Positions
- comment: Load config data to PLC
- comment: HMI - Position Rack A1
- comment: HMI - Position Rack
- comment: HMI - Position Rack B2
- comment: HMI - Position Rack C3

### HMI - run HBW axis  (id eac85a93.4f949)
types: function 13, OPCUA-IIoT-Response 8, OPCUA-IIoT-Write 6, ui_text 6, comment 5, ui_button 4, link out 3, OPCUA-IIoT-Read 2, ui_dropdown 1, OPCUA-IIoT-Inject 1, OPCUA-IIoT-Listener 1, ui_switch 1, ui_ui_control 1, debug 1
opc ua node ids (14): `ns=3;s="gtyp_Setup"."di_Pos_Horizontal"`, `ns=3;s="gtyp_Setup"."di_Pos_Horizontal"", "`, `ns=3;s="gtyp_Setup"."di_Pos_Rotate"`, `ns=3;s="gtyp_Setup"."di_Pos_Rotate"", "`, `ns=3;s="gtyp_Setup"."di_Pos_Vertical"`, `ns=3;s="gtyp_Setup"."di_Pos_Vertical"", "`, `ns=3;s="gtyp_Setup"."i_Pos_Selection"`, `ns=3;s="gtyp_Setup"."i_Pos_Selection"", "`, `ns=3;s="gtyp_Setup"."x_Final_Positioning"`, `ns=3;s="gtyp_Setup"."x_Home_Positioning"`, `ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"`, `ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"", "`, `ns=3;s="gtyp_Setup"."x_Start_Offset"`, `ns=3;s="gtyp_Setup"."x_Start_Positioning"`
- comment: HMI - move to position
- comment: HMI - position setpoints
- comment: HMI - start positioning
- comment: HMI - change tab triggers OPCUA read
- comment: Position change triggers group visibility

### HMI - VGR Positions  (id 881fbb6.2d64cc8)
types: function 87, OPCUA-IIoT-Response 40, OPCUA-IIoT-Write 38, ui_numeric 38, comment 14, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Read 2, link in 2, debug 2, OPCUA-IIoT-Listener 1, link out 1, ui_template 1
opc ua node ids (56): `ns=3;s="gtyp_VGR"."di_Offset_Pos_DSI_NFC_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_DSO_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_horizontal"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_MPO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_vertical"`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."di_Target_Position"`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_VGR"."horizontal_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_VGR"."rotate_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_VGR"."rotate_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_VGR"."rotate_Axis"."di_Target_Position"`, `ns=3;s="gtyp_VGR"."rotate_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_VGR"."rotate_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_VGR"."rotate_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_VGR"."vertical_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_VGR"."vertical_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_VGR"."vertical_Axis"."di_Target_Position"`, `ns=3;s="gtyp_VGR"."vertical_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_VGR"."vertical_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_VGR"."vertical_Axis"."x_Position_Reached"", "`
- comment: HMI - Picture Box
- comment: read real values from PLC
- comment: HMI - Positions
- comment: HMI - Positions - DSI
- comment: HMI - Positions - DSO
- comment: HMI - Positions - HBW
- comment: HMI - Positions - MPO
- comment: HMI - Positions - NFC
- comment: Load config data to PLC
- comment: HMI - Positions - NiO
- comment: HMI - Positions - Blue
- comment: HMI - Positions - Red
- comment: HMI - Positions - White
- comment: HMI - Positions - Color Reader

### HMI - run VGR axis  (id b495b31e.fe8338)
types: function 7, ui_text 6, OPCUA-IIoT-Write 5, OPCUA-IIoT-Response 5, comment 4, ui_button 3, link in 3, ui_dropdown 1, ui_switch 1, ui_ui_control 1
opc ua node ids (5): `ns=3;s="gtyp_Setup"."i_Pos_Selection"`, `ns=3;s="gtyp_Setup"."x_Final_Positioning"`, `ns=3;s="gtyp_Setup"."x_Home_Positioning"`, `ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"`, `ns=3;s="gtyp_Setup"."x_Start_Positioning"`
- comment: HMI - select position
- comment: HMI - move to position
- comment: HMI - position setpoints
- comment: HMI - start positioning

### HMI - SSC Positions  (id 96ccbb8c.f85068)
types: function 17, OPCUA-IIoT-Response 6, comment 4, OPCUA-IIoT-Write 4, ui_numeric 4, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Read 2, OPCUA-IIoT-Listener 1, ui_template 1, debug 1, link in 1
opc ua node ids (16): `ns=3;s="gtyp_SSC"."Horizontal_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_SSC"."Horizontal_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_SSC"."Horizontal_Axis"."di_Target_Position"`, `ns=3;s="gtyp_SSC"."Horizontal_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_SSC"."Horizontal_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_SSC"."Horizontal_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."di_Actual_Position"`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."di_Actual_Position"", "`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."di_Target_Position"`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."di_Target_Position"", "`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."x_Position_Reached"`, `ns=3;s="gtyp_SSC"."Vertical_Axis"."x_Position_Reached"", "`, `ns=3;s="gtyp_SSC"."di_Pos_Centre_Horizontal"`, `ns=3;s="gtyp_SSC"."di_Pos_Centre_Vertical"`, `ns=3;s="gtyp_SSC"."di_Pos_HBW_Horizontal"`, `ns=3;s="gtyp_SSC"."di_Pos_HBW_Vertical"`
- comment: HMI - Picture Box
- comment: read real values from PLC
- comment: HMI - Positions
- comment: Load config data to PLC

### HMI - run SSC (camera) axis  (id 410fcde3.56d53c)
types: function 6, OPCUA-IIoT-Write 4, OPCUA-IIoT-Response 4, comment 4, ui_text 4, link in 3, ui_button 2, ui_dropdown 1, ui_switch 1, ui_ui_control 1
opc ua node ids (4): `ns=3;s="gtyp_Setup"."i_Pos_Selection"`, `ns=3;s="gtyp_Setup"."x_Home_Positioning"`, `ns=3;s="gtyp_Setup"."x_Set_Pos_Activ"`, `ns=3;s="gtyp_Setup"."x_Start_Positioning"`
- comment: HMI - select position
- comment: HMI - move to position
- comment: HMI - position setpoints
- comment: HMI - start positioning

### HMI - Calibration color sensor  (id d157eff7.cfa8)
types: ui_text 12, function 11, OPCUA-IIoT-Response 7, OPCUA-IIoT-Write 6, ui_button 4, comment 4, ui_switch 1, OPCUA-IIoT-Read 1, OPCUA-IIoT-Inject 1, OPCUA-IIoT-Listener 1, debug 1, ui_dropdown 1, ui_ui_control 1
opc ua node ids (28): `ns=3;s="gtyp_SLD"."w_Threshold_Red_Blue"`, `ns=3;s="gtyp_SLD"."w_Threshold_Red_Blue"", "`, `ns=3;s="gtyp_SLD"."w_Threshold_White_Red"`, `ns=3;s="gtyp_SLD"."w_Threshold_White_Red"", "`, `ns=3;s="gtyp_SSC"."w_Threshold_Red_Blue"`, `ns=3;s="gtyp_SSC"."w_Threshold_Red_Blue"", "`, `ns=3;s="gtyp_SSC"."w_Threshold_White_Red"`, `ns=3;s="gtyp_SSC"."w_Threshold_White_Red"", "`, `ns=3;s="gtyp_Setup"."i_Color_Sensor_Selection"`, `ns=3;s="gtyp_Setup"."i_Color_Sensor_Selection"", "`, `ns=3;s="gtyp_Setup"."w_Actual_ColorValue"`, `ns=3;s="gtyp_Setup"."w_Actual_ColorValue"", "`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_Blue"`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_Blue"", "`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_Red"`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_Red"", "`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_White"`, `ns=3;s="gtyp_Setup"."w_Calib_ColorValue_White"", "`, `ns=3;s="gtyp_Setup"."w_Threshold_Red_Blue"`, `ns=3;s="gtyp_Setup"."w_Threshold_Red_Blue"", "`, `ns=3;s="gtyp_Setup"."w_Threshold_White_Red"`, `ns=3;s="gtyp_Setup"."w_Threshold_White_Red"", "`, `ns=3;s="gtyp_Setup"."x_Calculate_Value_Color"`, `ns=3;s="gtyp_Setup"."x_Color_Sensor_Calibration"`, `ns=3;s="gtyp_Setup"."x_Color_Sensor_Calibration"", "`, `ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_Blue"`, `ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_Red"`, `ns=3;s="gtyp_Setup"."x_Set_Calib_Value_Color_White"`
- comment: HMI - read color sensor calibration data
- comment: HMI - calibrate color sensor
- comment: Calculate threshold
- comment: actual threshold values

### HMI - Calibration SLD pushout  (id 18869de1.83d712)
types: function 13, OPCUA-IIoT-Response 7, OPCUA-IIoT-Write 5, ui_text 4, ui_numeric 3, comment 2, OPCUA-IIoT-Read 2, OPCUA-IIoT-Inject 2, OPCUA-IIoT-Listener 2, ui_button 1, ui_switch 1
opc ua node ids (15): `ns=3;s="gtyp_SLD"."i_CounterValue_Blue"`, `ns=3;s="gtyp_SLD"."i_CounterValue_Blue"", "`, `ns=3;s="gtyp_SLD"."i_CounterValue_Red"`, `ns=3;s="gtyp_SLD"."i_CounterValue_Red"", "`, `ns=3;s="gtyp_SLD"."i_CounterValue_White"`, `ns=3;s="gtyp_SLD"."i_CounterValue_White"", "`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Blue"`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Blue"", "`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Red"`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_Red"", "`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_White"`, `ns=3;s="gtyp_Setup"."i_Calib_CounterValue_White"", "`, `ns=3;s="gtyp_Setup"."x_Counter_Value_Calibration"`, `ns=3;s="gtyp_Setup"."x_Counter_Value_Calibration"", "`, `ns=3;s="gtyp_Setup"."x_Set_CounterValues"`
- comment: HMI - Calibrate SLD push out values
- comment: HMI - set calibration values

### Save/Load Config Data  (id bcaa3a6a.3bdbe8)
types: function 5, comment 3, csv 2, OPCUA-IIoT-Response 2, debug 2, ui_button 2, ui_text 2, file 1, http in 1, http response 1, ui_template 1, OPCUA-IIoT-Read 1, file in 1, OPCUA-IIoT-Write 1, link out 1, catch 1, ui_toast 1
opc ua node ids (59): `ns=3;s="gtyp_HBW"."di_Offset_Pos_Belt_Vertical"`, `ns=3;s="gtyp_HBW"."di_Offset_Pos_Rack_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosBelt_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosBelt_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_A1_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_A1_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_B2_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_B2_Vertical"`, `ns=3;s="gtyp_HBW"."di_PosRack_C3_Horizontal"`, `ns=3;s="gtyp_HBW"."di_PosRack_C3_Vertical"`, `ns=3;s="gtyp_SLD"."i_CounterValue_Blue"`, `ns=3;s="gtyp_SLD"."i_CounterValue_Red"`, `ns=3;s="gtyp_SLD"."i_CounterValue_White"`, `ns=3;s="gtyp_SLD"."w_Threshold_Red_Blue"`, `ns=3;s="gtyp_SLD"."w_Threshold_White_Red"`, `ns=3;s="gtyp_SSC"."di_Pos_Centre_Horizontal"`, `ns=3;s="gtyp_SSC"."di_Pos_Centre_Vertical"`, `ns=3;s="gtyp_SSC"."di_Pos_HBW_Horizontal"`, `ns=3;s="gtyp_SSC"."di_Pos_HBW_Vertical"`, `ns=3;s="gtyp_SSC"."w_Threshold_Red_Blue"`, `ns=3;s="gtyp_SSC"."w_Threshold_White_Red"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_DSI_NFC_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_DSO_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_horizontal"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_HBW_vertical"`, `ns=3;s="gtyp_VGR"."di_Offset_Pos_MPO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_Color_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_DSI_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_DSO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_Collect_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_Discard_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_HBW_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_MPO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_NFC_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_NiO_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Blue_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_Red_vertical"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_horizontal"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_rotate"`, `ns=3;s="gtyp_VGR"."di_Pos_SLD_White_vertical"`
- comment: Save config data (with Download Link)
- comment: Load config data to PLC
- comment: file handling error

### Sync Time  (id 1f753370.3a7abd)
types: debug 10, function 6, ui_text 3, comment 3, inject 2, delay 2, mqtt out 2, mqtt in 1, exec 1, link in 1
mqtt in: ['i/#']
mqtt out: ['c/cam', 'fl/broadcast']
- comment: Stock HBW - actual values to MQTT - Read
- comment: set time Raspi
- comment: set time TXT Controller

## MQTT topics (all)
- mqtt in: `f/i/nfc/ds`, `f/i/order`, `f/i/state/dsi`, `f/i/state/dso`, `f/i/state/hbw`, `f/i/state/mpo`, `f/i/state/sld`, `f/i/state/vgr`, `f/i/stock`, `f/o/nfc/ds`, `f/o/order`, `f/o/state/ack`, `fl/hbw/ack`, `fl/i/nfc/ds`, `fl/mpo/ack`, `fl/sld/ack`, `fl/ssc/joy`, `fl/vgr/do`, `i/#`, `i/alert`, `i/bme680`, `i/broadcast`, `i/cam`, `i/ldr`, `i/ptu/pos`, `o/ptu`
- mqtt out: `c/bme680`, `c/cam`, `c/ldr`, `f/i/alert`, `f/i/nfc/ds`, `f/i/order`, `f/i/state/dsi`, `f/i/state/dso`, `f/i/state/hbw`, `f/i/state/mpo`, `f/i/state/sld`, `f/i/state/vgr`, `f/i/stock`, `f/o/nfc/ds`, `f/o/order`, `f/o/state/ack`, `fl/broadcast`, `fl/o/nfc/ds`, `i/ptu/pos`, `o/ptu`
