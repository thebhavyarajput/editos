/**
 * FrameAI CEP Panel — WebSocket Server (Node.js layer)
 * 
 * Listens on localhost:9001 for JSON commands from the Python backend.
 * Bridges to ExtendScript via CSInterface.evalScript().
 * 
 * Install dependencies: npm install ws
 */

var WebSocketServer = require('ws').Server;

module.exports = {
  start: function(csInterface, onStatus) {
    var PORT = 9001;
    var wss = new WebSocketServer({ host: 'localhost', port: PORT });

    onStatus('FrameAI bridge listening on ws://localhost:' + PORT);
    console.log('[FrameAI] WebSocket server started on port ' + PORT);

    wss.on('connection', function(ws) {
      console.log('[FrameAI] Python backend connected');
      onStatus('✓ Python backend connected');

      ws.on('message', function(data) {
        try {
          var msg = JSON.parse(data);
          var cmd = msg.command;
          var params = msg.params || {};

          console.log('[FrameAI] Command:', cmd, params);

          // Build ExtendScript call
          var script = buildScript(cmd, params);
          if (!script) {
            ws.send(JSON.stringify({ success: false, error: 'Unknown command: ' + cmd }));
            return;
          }

          csInterface.evalScript(script, function(result) {
            var success = result !== 'undefined' && result !== 'false' && result !== null;
            ws.send(JSON.stringify({ success: success, result: result }));
          });

        } catch (e) {
          console.error('[FrameAI] Error:', e);
          ws.send(JSON.stringify({ success: false, error: e.message }));
        }
      });

      ws.on('close', function() {
        console.log('[FrameAI] Backend disconnected');
        onStatus('Backend disconnected — waiting...');
      });
    });

    wss.on('error', function(err) {
      console.error('[FrameAI] Server error:', err);
      onStatus('Error: ' + err.message);
    });
  }
};

/** Map command names to ExtendScript function calls */
function buildScript(cmd, params) {
  switch(cmd) {
    case 'importClips':
      var pathList = params.paths.map(function(p) { return '"' + p + '"'; }).join(',');
      return 'FrameAI.importClips([' + pathList + '])';

    case 'createSequence':
      return 'FrameAI.createSequence("' + params.name + '",' + params.width + ',' + params.height + ',' + params.fps + ')';

    case 'placeClip':
      return 'FrameAI.placeClip("' + params.path + '",' + params.offset + ',' + params.inPoint + ',' + params.outPoint + ',"' + params.transition + '")';

    case 'applyColorGrade':
      return 'FrameAI.applyColorGrade("' + params.grade + '")';

    case 'addCaption':
      return 'FrameAI.addCaption("' + params.text.replace(/"/g, '\\"') + '",' + params.start + ',' + params.end + ',"' + params.style + '")';

    case 'export':
      return 'FrameAI.exportMedia("' + params.output + '","' + params.format + '","' + params.preset + '")';

    default:
      return null;
  }
}
