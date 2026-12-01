import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div style={{ padding: 32, fontFamily: "Inter, sans-serif", maxWidth: 640, margin: "40px auto", background: "#fff", borderRadius: 16, border: "1px solid #f0e2e8" }}>
          <h2 style={{ marginTop: 0, color: "#1d2448" }}>StyleRent encountered an unexpected UI error</h2>
          <p style={{ color: "#6c6a7c", fontSize: 14 }}>{this.state.error.message}</p>
          <button
            onClick={() => window.location.reload()}
            style={{ background: "#d93870", color: "#fff", border: "none", borderRadius: 10, padding: "10px 18px", cursor: "pointer", fontWeight: 600 }}
          >
            Reload App
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <AppErrorBoundary>
      <App />
    </AppErrorBoundary>
  </React.StrictMode>
);
