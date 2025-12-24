"use client";

import { useState, useRef } from "react";
import Image from "next/image";
import Script from "next/script";
import Wardrobe from "./components/Wardrobe";
import Moodboard from "./components/Moodboard";

export default function Home() {
  const [photo, setPhoto] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [meshUrl, setMeshUrl] = useState<string | null>(null);
  const [show3D, setShow3D] = useState(false);
  const [generating3D, setGenerating3D] = useState<string | null>(null);
  const [meshError, setMeshError] = useState(false);
  const [isDraggingOver, setIsDraggingOver] = useState(false);
  const [scene, setScene] = useState<string | null>(null);
  const dragCounter = useRef(0);

  const handleGenerate3D = async (imageFilename: string) => {
    if (!imageFilename) return;
    setGenerating3D("Sculpting Mesh...");
    setMeshError(false);
    setMeshUrl(null);

    // Simulate texture stage update after 45s
    const textureTimeout = setTimeout(() => {
      setGenerating3D("Applying PBR Textures...");
    }, 45000);

    try {
      const response = await fetch("http://localhost:8000/api/generate-3d", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image_filename: imageFilename }),
      });
      const data = await response.json();
      if (data.status === "success" && data.mesh_url) {
        setMeshUrl(data.mesh_url);
        setShow3D(true);
      } else {
        setMeshError(true);
      }
    } catch (error) {
      console.error("3D generation failed:", error);
      setMeshError(true);
    } finally {
      clearTimeout(textureTimeout);
      setGenerating3D(null);
    }
  };

  const handleTryOn = async (overrideUrl?: string) => {
    const activeUrl = overrideUrl || url;
    if (!photo || !activeUrl) return;

    if (overrideUrl) setUrl(activeUrl);

    setLoading(true);
    setResult(null);
    setMeshUrl(null);
    setShow3D(false);

    const formData = new FormData();
    formData.append("user_photo", photo);
    formData.append("request_data", JSON.stringify({
      product_urls: [activeUrl],
      scene: scene
    }));

    try {
      const response = await fetch("http://localhost:8000/api/try-on", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();
      setResult(data);
      if (data.status === "success" && data.result?.image_filename) {
        handleGenerate3D(data.result.image_filename);

        // Update Wardrobe via custom event
        window.dispatchEvent(new CustomEvent("vto-new-item", {
          detail: {
            image_url: data.result.result_url,
            product_url: activeUrl,
            title: data.product?.title || "New Style"
          }
        }));
      }
    } catch (error) {
      console.error("Try-on failed:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-white font-sans selection:bg-cyan-500/30">
      <Script
        type="module"
        src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.3.0/model-viewer.min.js"
      />

      {/* Hero Header & Action Area */}
      <section className="pt-32 pb-20 px-6 max-w-7xl mx-auto flex flex-col items-center">
        {/* Main Central Header */}
        <div className="text-center mb-16">
          <h1 className="text-6xl md:text-8xl font-black leading-[0.85] tracking-tighter mb-4">
            AI Powered <br />
            <span className="text-neon">Virtual Try-On</span>
          </h1>
          <p className="text-base text-gray-400 max-w-xl mx-auto font-medium leading-relaxed mt-6">
            Experience the future of fashion instantly with high-fidelity AI and interactive 3D modeling.
          </p>
        </div>

        <Wardrobe />

        {/* URL Input Section - Unified Top Bar */}
        <div className="w-full max-w-4xl mb-12 animate-in fade-in slide-in-from-top-4 duration-700">
          <div className="relative group bg-slate-900/40 border border-white/5 rounded-2xl p-4 backdrop-blur-xl">
            <div className="flex flex-col md:flex-row gap-6 items-start md:items-center">
              <div className="flex-1 w-full">
                <label className="block text-[10px] font-black text-cyan-400 uppercase tracking-widest mb-2 ml-1">
                  Destination URL
                </label>
                <input
                  type="text"
                  placeholder="Paste product link (Amazon, Zara, H&M...)"
                  className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 focus:outline-none focus:border-cyan-500/50 transition-all placeholder:text-gray-600 text-xs font-medium"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
              </div>

              {/* Mood Selector */}
              <div className="w-full md:w-auto">
                <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2 ml-1">
                  Lifestyle Mood
                </label>
                <div className="flex bg-black/40 p-1 rounded-xl border border-white/5 gap-1">
                  {[
                    { id: null, label: 'Default', icon: '✨' },
                    { id: 'urban', label: 'Urban', icon: '🏙️' },
                    { id: 'nature', label: 'Nature', icon: '🌲' },
                    { id: 'studio', label: 'Studio', icon: '📸' }
                  ].map((m) => (
                    <button
                      key={m.label}
                      onClick={() => setScene(m.id)}
                      className={`flex flex-col items-center justify-center px-4 py-1.5 rounded-lg transition-all min-w-[65px] ${scene === m.id ? 'bg-cyan-500 text-black shadow-lg shadow-cyan-500/20' : 'text-gray-500 hover:text-gray-300'}`}
                    >
                      <span className="text-sm mb-0.5">{m.icon}</span>
                      <span className="text-[8px] font-black uppercase tracking-tighter">{m.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* The Workbench - Side-by-Side Photos + Central Action */}
        <div
          className={`w-full max-w-7xl bg-slate-900/30 border border-white/5 rounded-[2.5rem] p-8 backdrop-blur-2xl transition-all duration-500 ${isDraggingOver ? "shadow-[0_0_50px_rgba(0,242,255,0.4)] border-cyan-500/30 bg-slate-800/40" : ""
            }`}
          onDragEnter={(e) => {
            e.preventDefault();
            dragCounter.current++;
            if (e.dataTransfer.types.includes("product_url")) setIsDraggingOver(true);
          }}
          onDragOver={(e) => e.preventDefault()}
          onDragLeave={(e) => {
            e.preventDefault();
            dragCounter.current--;
            if (dragCounter.current === 0) setIsDraggingOver(false);
          }}
          onDrop={(e) => {
            e.preventDefault();
            dragCounter.current = 0;
            setIsDraggingOver(false);
            const productUrl = e.dataTransfer.getData("product_url");
            if (productUrl) handleTryOn(productUrl);
          }}
        >
          <div className="grid lg:grid-cols-[1fr_200px_1fr] gap-8 items-center">
            {/* Left Column: Your Silhouette */}
            <div className="space-y-4">
              <div className="flex items-center justify-between px-2">
                <label className="text-[11px] font-black text-gray-400 uppercase tracking-widest">
                  Actual Silhouette
                </label>
                {photo && (
                  <button
                    onClick={() => setPhoto(null)}
                    className="text-[9px] font-bold text-red-400/50 hover:text-red-400 uppercase tracking-tighter transition-colors"
                  >
                    Replace
                  </button>
                )}
              </div>
              <div
                className="aspect-[3/4] border border-cyan-500/10 rounded-3xl flex flex-col items-center justify-center cursor-pointer hover:border-cyan-500/30 transition-all relative overflow-hidden bg-white/5 group shadow-inner"
                onClick={() => document.getElementById("photo-input")?.click()}
              >
                {photo ? (
                  <img
                    src={URL.createObjectURL(photo)}
                    alt="Preview"
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <div className="text-center p-8">
                    <div className="w-14 h-14 border border-cyan-500/20 rounded-full flex items-center justify-center mx-auto mb-4 group-hover:bg-cyan-500/10 transition-colors">
                      <span className="text-2xl text-cyan-400/40">+</span>
                    </div>
                    <p className="text-[10px] font-black text-gray-600 uppercase tracking-widest leading-relaxed">
                      Upload <br /> Source Photo
                    </p>
                  </div>
                )}
                <input
                  id="photo-input"
                  type="file"
                  className="hidden"
                  onChange={(e) => setPhoto(e.target.files?.[0] || null)}
                />
              </div>
            </div>

            {/* Middle Column: Central Trigger */}
            <div className="flex flex-col items-center justify-center gap-6 py-8">
              <div className="w-[1px] h-20 bg-gradient-to-t from-cyan-500/50 to-transparent lg:block hidden" />
              <button
                onClick={() => handleTryOn()}
                disabled={loading || !photo || !url}
                className="group relative w-20 h-20 bg-cyan-500 text-black rounded-full flex items-center justify-center shadow-[0_0_30px_rgba(0,242,255,0.4)] hover:shadow-[0_0_50px_rgba(0,242,255,0.6)] hover:scale-110 active:scale-95 transition-all disabled:opacity-10 disabled:grayscale disabled:scale-100"
              >
                {loading ? (
                  <span className="w-8 h-8 border-4 border-black/20 border-t-black rounded-full animate-spin" />
                ) : (
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="w-8 h-8">
                    <path d="M5 12h14M12 5l7 7-7 7" />
                  </svg>
                )}
                <span className="absolute -bottom-10 whitespace-nowrap text-[9px] font-black uppercase tracking-[0.3em] text-cyan-400 opacity-0 group-hover:opacity-100 transition-opacity">
                  Generate Magic
                </span>
              </button>
              <div className="w-[1px] h-20 bg-gradient-to-b from-cyan-500/50 to-transparent lg:block hidden" />
            </div>

            {/* Right Column: Intelligence Output */}
            <div className="space-y-4">
              <div className="flex items-center justify-between px-2">
                <label className="text-[11px] font-black text-cyan-400 uppercase tracking-widest">
                  Intelligence Output
                </label>
                {result && result.status === "success" && (
                  <div className="flex bg-black/40 backdrop-blur-md rounded-lg p-0.5 border border-white/5">
                    <button
                      onClick={() => setShow3D(false)}
                      className={`px-3 py-1 rounded-md text-[8px] font-black uppercase tracking-tighter transition-all ${!show3D ? 'bg-cyan-500 text-black' : 'text-gray-500'}`}
                    >
                      2D
                    </button>
                    <button
                      onClick={() => {
                        setShow3D(true);
                        if (!meshUrl && !generating3D && result.result?.image_filename) {
                          handleGenerate3D(result.result.image_filename);
                        }
                      }}
                      className={`px-3 py-1 rounded-md text-[8px] font-black uppercase tracking-tighter transition-all ${show3D ? 'bg-cyan-500 text-black' : 'text-gray-500'}`}
                    >
                      3D
                    </button>
                  </div>
                )}
              </div>

              <div className="aspect-[3/4] border border-cyan-500/10 rounded-3xl relative overflow-hidden bg-white/5 shadow-inner">
                {result && result.status === "success" ? (
                  <div className="w-full h-full">
                    {show3D ? (
                      meshUrl ? (
                        <div className="w-full h-full relative">
                          <model-viewer
                            id="custom-viewer"
                            src={meshUrl}
                            camera-controls
                            auto-rotate
                            shadow-intensity="1"
                            environment-image="neutral"
                            style={{ width: '100%', height: '100%', backgroundColor: 'transparent' } as React.CSSProperties}
                          ></model-viewer>

                          <div className="absolute bottom-16 left-4 right-4 bg-black/60 backdrop-blur-xl border border-white/10 p-4 rounded-2xl flex flex-col gap-3 animate-in fade-in slide-in-from-bottom-2 duration-500">
                            <div className="flex justify-between items-center px-1">
                              <span className="text-[8px] font-black uppercase tracking-widest text-cyan-400">Interactive Customizer</span>
                              <div className="flex items-center gap-2">
                                <button
                                  onClick={async () => {
                                    const viewer = document.querySelector("#custom-viewer") as any;
                                    const canvas = viewer?.shadowRoot?.querySelector("canvas");
                                    if (!canvas) return;

                                    const stream = canvas.captureStream(30);
                                    const recorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
                                    const chunks: Blob[] = [];

                                    recorder.ondataavailable = (e) => chunks.push(e.data);
                                    recorder.onstop = () => {
                                      const blob = new Blob(chunks, { type: 'video/webm' });
                                      const url = URL.createObjectURL(blob);
                                      const a = document.createElement("a");
                                      a.href = url;
                                      a.download = "omnitry_360_reel.webm";
                                      a.click();
                                    };

                                    recorder.start();
                                    setTimeout(() => recorder.stop(), 5000); // 5s reel
                                  }}
                                  className="text-[8px] font-black uppercase tracking-tighter bg-cyan-500/20 text-cyan-400 px-2 py-1 rounded border border-cyan-500/30 hover:bg-cyan-500 hover:text-black transition-all"
                                >
                                  Generate 360 Reel
                                </button>
                                <span className="text-[8px] font-bold text-gray-500 italic">v2.1</span>
                              </div>
                            </div>
                            <div className="flex items-center gap-4">
                              <label className="text-[7px] font-black text-gray-400 uppercase tracking-widest min-w-[50px]">Hue Shift</label>
                              <input
                                type="range"
                                min="0"
                                max="360"
                                defaultValue="0"
                                className="flex-1 h-1 bg-white/10 rounded-lg appearance-none cursor-pointer accent-cyan-500 transition-all hover:bg-white/20"
                                onChange={(e) => {
                                  const val = e.target.value;
                                  const viewer = document.querySelector("#custom-viewer") as HTMLElement;
                                  if (viewer) viewer.style.filter = `hue-rotate(${val}deg)`;
                                }}
                              />
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div className="w-full h-full flex flex-col items-center justify-center bg-slate-900/80 backdrop-blur-md">
                          <div className="relative w-20 h-20 mb-6">
                            <div className="absolute inset-0 border-4 border-cyan-500/20 rounded-full" />
                            <div className="absolute inset-0 border-4 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                            <div className="absolute inset-4 border-2 border-cyan-500/10 rounded-full animate-pulse" />
                          </div>
                          <p className="text-[10px] font-black text-cyan-400 uppercase tracking-[0.3em] animate-pulse">
                            {generating3D || "Preparing 3D..."}
                          </p>
                          <p className="text-[8px] text-gray-500 mt-2 uppercase font-bold tracking-widest">
                            {meshError ? "Generation Error - Retry" : "Constructing Mesh"}
                          </p>
                        </div>
                      )
                    ) : (
                      <img
                        src={result.result?.result_url}
                        alt="AI Result"
                        className="w-full h-full object-contain animate-in fade-in zoom-in-95 duration-700"
                      />
                    )}
                  </div>
                ) : (
                  <div className="w-full h-full flex flex-col items-center justify-center p-8 opacity-20">
                    <div className="w-14 h-14 border border-white/20 rounded-full flex items-center justify-center mb-4">
                      <div className="w-6 h-6 bg-white/10 rounded-full" />
                    </div>
                    <p className="text-[10px] font-black text-white uppercase tracking-widest text-center">
                      Awaiting <br /> Generation
                    </p>
                  </div>
                )}

                {/* Status Badge */}
                {result && result.status === "success" && (
                  <div className="absolute bottom-4 left-4 right-4 flex justify-between items-center pointer-events-none">
                    <div className="bg-black/60 backdrop-blur-md px-3 py-1.5 rounded-lg border border-white/5 text-[8px] font-bold text-gray-400 uppercase tracking-widest">
                      {show3D ? 'Volumetric' : 'Neural 2D'}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Intelligence Dashboard - Information Area below Photos */}
        {result && result.status === "success" && (
          <div className="w-full max-w-4xl mt-12 mx-auto animate-in fade-in slide-in-from-bottom-8 duration-1000">
            {/* Product Analysis Dashboard */}
            <div className="bg-slate-900/40 rounded-[2.5rem] border border-white/5 p-10 space-y-8 backdrop-blur-xl shadow-2xl">
              <div>
                <h3 className="text-xl md:text-3xl font-black leading-[0.9] tracking-tighter mb-4 text-white">
                  {result.product?.title || "Identified Style"}
                </h3>
                <div className="flex flex-wrap gap-2">
                  <span className="bg-cyan-500/10 text-cyan-400 px-3 py-1 rounded-lg text-[9px] font-black uppercase tracking-wider border border-cyan-500/20">
                    {result.product?.category || "Apparel"}
                  </span>
                  <span className="bg-white/5 text-gray-500 px-3 py-1 rounded-lg text-[9px] font-black uppercase tracking-wider border border-white/10">
                    Premium Fabric Detection
                  </span>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-8">
                <div className="space-y-4">
                  <h4 className="text-[10px] font-black text-white/40 uppercase tracking-[0.3em]">AI Stylist Analysis</h4>
                  <div className="bg-cyan-500/5 border-l-4 border-cyan-500 p-8 rounded-r-3xl h-full">
                    <p className="text-xl text-cyan-100/95 leading-relaxed font-medium italic">
                      "{result.styling_advice || "Our neural stylist is processing your geometry..."}"
                    </p>
                  </div>
                </div>

                <div className="space-y-4">
                  <h4 className="text-[10px] font-black text-white/40 uppercase tracking-[0.3em]">Copilot Breakdown</h4>
                  <div className="bg-white/5 border-l-4 border-white/20 p-8 rounded-r-3xl h-full">
                    <div className="prose prose-invert prose-sm">
                      <p className="text-gray-300 leading-relaxed font-medium">
                        {result.copilot_analysis || "Visualizing fit and harmony..."}
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-4 pt-4">
                <button
                  onClick={() => window.open(result.result?.result_url, '_blank')}
                  className="flex-1 bg-white text-black py-5 rounded-2xl font-black text-[10px] uppercase tracking-widest hover:bg-cyan-50 transition-all shadow-xl active:scale-95"
                >
                  Export High-Res
                </button>
                <button className="flex-1 bg-slate-900 border border-white/10 text-white py-5 rounded-2xl font-black text-[10px] uppercase tracking-widest hover:bg-slate-800 transition-all active:scale-95">
                  Share Discovery
                </button>
              </div>
            </div>
          </div>
        )}
      </section>

      <Moodboard />

      {/* Error Message */}
      {result && result.status === "error" && (
        <div className="max-w-4xl mx-auto mt-12 p-6 bg-red-500/10 border border-red-500/20 rounded-2xl text-red-500 text-center font-black uppercase tracking-widest text-[10px]">
          Neural Link Failed: {result.message || "An unexpected error occurred. Please try again."}
        </div>
      )}

      {/* Footer */}
      <footer className="py-20 border-t border-white/5 text-center text-gray-700 text-[10px] font-black uppercase tracking-[0.4em]">
        All rights reserved @Arindam Roy
      </footer>
    </main>
  );
}
