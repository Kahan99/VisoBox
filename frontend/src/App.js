import React, { useState, useEffect, useRef, useCallback } from 'react';
import './App.css';

const WS_URL = `ws://${window.location.hostname}:8000/ws/stream`;
const FRAME_INTERVAL_MS = 150;   // ~6 fps — keeps CPU low while still feeling live
const RECONNECT_DELAY_MS = 3000; // wait 3 s before trying to reopen the socket

function App() {
  const [isStreaming, setIsStreaming]     = useState(false);
  const [processedImage, setProcessedImage] = useState(null);
  const [detections, setDetections]       = useState([]);
  const [status, setStatus]               = useState('Idle');
  const [cameraError, setCameraError]     = useState(null); // shown when permission is denied

  const videoRef       = useRef(null);
  const canvasRef      = useRef(null);
  const wsRef          = useRef(null);
  const frameTimerRef  = useRef(null);
  const reconnectTimer = useRef(null);
  const isStreamingRef = useRef(false); // ref mirror avoids stale-closure bugs

  // ── WebSocket ──────────────────────────────────────────────────────────────
  const connectWS = useCallback(() => {
    // Don't open a second socket if one is already alive.
    if (wsRef.current && wsRef.current.readyState < 2) return;

    setStatus('Connecting...');
    const ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      setStatus('Connected ✅');
    };

    ws.onerror = () => {
      // The browser never exposes the real error reason for security, so
      // we just tell the user something went wrong and let onclose retry.
      setStatus('WS Error ❌');
    };

    ws.onclose = () => {
      wsRef.current = null;

      // If the user stopped streaming deliberately we stay idle.
      // Otherwise try to reconnect automatically after a short delay.
      if (isStreamingRef.current) {
        setStatus('Reconnecting...');
        reconnectTimer.current = setTimeout(connectWS, RECONNECT_DELAY_MS);
      } else {
        setStatus('Idle');
      }
    };

    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.image)      setProcessedImage(data.image);
        if (data.detections) setDetections(data.detections);
        // Silently ignore error frames — the backend already logged them.
      } catch {
        console.warn('Received non-JSON WebSocket message — ignoring.');
      }
    };

    wsRef.current = ws;
  }, []);

  // ── Frame capture & send ───────────────────────────────────────────────────
  const sendFrame = useCallback(() => {
    if (!isStreamingRef.current) return;

    const ws     = wsRef.current;
    const video  = videoRef.current;
    const canvas = canvasRef.current;

    // If anything isn't ready yet just wait for the next tick.
    if (!video || !canvas || !ws || ws.readyState !== WebSocket.OPEN) {
      frameTimerRef.current = setTimeout(sendFrame, FRAME_INTERVAL_MS);
      return;
    }

    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    ws.send(canvas.toDataURL('image/jpeg', 0.6));

    frameTimerRef.current = setTimeout(sendFrame, FRAME_INTERVAL_MS);
  }, []);

  // ── Start streaming ────────────────────────────────────────────────────────
  const startCamera = useCallback(async () => {
    setCameraError(null); // clear any previous denied-permission message

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'user' },
      });
    } catch (err) {
      // NotAllowedError means the user clicked "Block" — show a helpful message.
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setCameraError('Camera access was denied. Please allow camera access in your browser settings and try again.');
      } else {
        setCameraError(`Camera error: ${err.message}`);
      }
      return;
    }

    // Set the streaming flag *before* touching the DOM so React has a chance
    // to render the <video> element before we try to assign srcObject.
    setIsStreaming(true);
    isStreamingRef.current = true;

    // One zero-delay tick is enough for React to flush the render.
    await new Promise((r) => setTimeout(r, 0));

    if (videoRef.current) {
      videoRef.current.srcObject = stream;
      await videoRef.current.play();
    }

    connectWS();
    // Give the WebSocket handshake half a second before sending the first frame.
    frameTimerRef.current = setTimeout(sendFrame, 500);
  }, [connectWS, sendFrame]);

  // ── Stop streaming ─────────────────────────────────────────────────────────
  const stopCamera = useCallback(() => {
    isStreamingRef.current = false;
    setIsStreaming(false);
    setProcessedImage(null);
    setDetections([]);
    setStatus('Idle');
    setCameraError(null);

    clearTimeout(frameTimerRef.current);
    clearTimeout(reconnectTimer.current);

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    if (videoRef.current && videoRef.current.srcObject) {
      videoRef.current.srcObject.getTracks().forEach((t) => t.stop());
      videoRef.current.srcObject = null;
    }
  }, []);

  // Clean up everything when the component unmounts (e.g. page navigation).
  useEffect(() => () => stopCamera(), [stopCamera]);

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="App">
      <header>
        <h1>VisoBox</h1>
        <p>AI-Powered Real-Time Face Detection</p>
        <span className="status-badge">{status}</span>
      </header>

      <div className="container">
        {/* ── Video feed ── */}
        <div className="video-section">
          <div className="video-wrapper">
            {/*
              Keep the <video> element in the DOM at all times.
              If we conditionally rendered it, videoRef.current would be null
              the moment startCamera runs and the srcObject assignment would throw.
              Instead we just hide it behind the processed image when that's available.
            */}
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              style={{
                width: '100%', height: '100%', objectFit: 'cover',
                display: processedImage ? 'none' : 'block',
              }}
            />

            {processedImage && (
              <img src={processedImage} alt="Live feed with face detection boxes" />
            )}

            {!isStreaming && !processedImage && !cameraError && (
              <div className="offline-msg">Camera Offline</div>
            )}

            {cameraError && (
              <div className="camera-error-msg">{cameraError}</div>
            )}
          </div>

          <div className="controls">
            <button id="toggle-btn" onClick={isStreaming ? stopCamera : startCamera}>
              {isStreaming ? 'Stop VisoBox' : 'Start VisoBox'}
            </button>
          </div>

          {/* Off-screen canvas used only for capturing individual frames */}
          <canvas ref={canvasRef} width="640" height="480" style={{ display: 'none' }} />
        </div>

        {/* ── Detection data table ── */}
        <div className="data-section">
          <h2>Live Detection Data</h2>
          <table className="roi-table">
            <thead>
              <tr>
                <th>X</th><th>Y</th><th>W</th><th>H</th><th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {detections.length > 0 ? (
                detections.map((d, i) => (
                  <tr key={i}>
                    <td>{Math.round(d.x)}</td>
                    <td>{Math.round(d.y)}</td>
                    <td>{Math.round(d.width)}</td>
                    <td>{Math.round(d.height)}</td>
                    <td className="confidence">{(d.confidence * 100).toFixed(1)}%</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="5" style={{ textAlign: 'center', color: '#8b949e', paddingTop: '2rem' }}>
                    {isStreaming ? 'No faces detected yet' : 'No face detections yet — start the camera above'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default App;
