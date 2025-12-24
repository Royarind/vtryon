"use client";

import { useState, useRef, useEffect } from "react";

interface MoodboardItem {
    id: string;
    image_url: string;
    x: number;
    y: number;
    z: number;
    scale: number;
    rotation: number;
}

export default function Moodboard() {
    const [items, setItems] = useState<MoodboardItem[]>([]);
    const canvasRef = useRef<HTMLDivElement>(null);
    const [activeId, setActiveId] = useState<string | null>(null);

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault();
        const productUrl = e.dataTransfer.getData("product_url");
        const imageUrl = e.dataTransfer.getData("image_url"); // We might need to send image_url too

        if (!imageUrl) return;

        const rect = canvasRef.current?.getBoundingClientRect();
        if (!rect) return;

        const x = e.clientX - rect.left - 50;
        const y = e.clientY - rect.top - 50;

        const newItem: MoodboardItem = {
            id: `mb_${Date.now()}`,
            image_url: imageUrl,
            x: x,
            y: y,
            z: items.length,
            scale: 1,
            rotation: 0
        };

        setItems([...items, newItem]);
    };

    const handleDragOver = (e: React.DragEvent) => e.preventDefault();

    return (
        <div className="w-full max-w-7xl mx-auto px-6 mb-24">
            <div className="flex items-center gap-6 mb-8">
                <h2 className="text-4xl font-black uppercase tracking-tighter text-white">OOTD <span className="text-cyan-400">Lab</span></h2>
                <div className="flex-1 h-[1px] bg-white/10" />
                <button
                    onClick={() => setItems([])}
                    className="text-[10px] font-black uppercase tracking-widest text-gray-500 hover:text-red-400 transition-colors"
                >
                    Reset Canvas
                </button>
            </div>

            <div
                ref={canvasRef}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                className="relative w-full aspect-[21/9] bg-slate-900/40 border border-white/5 rounded-[3rem] overflow-hidden backdrop-blur-xl shadow-inner group"
            >
                {items.length === 0 && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center opacity-20">
                        <div className="w-20 h-20 border-2 border-dashed border-gray-500 rounded-full flex items-center justify-center mb-4">
                            <span className="text-2xl">+</span>
                        </div>
                        <p className="text-[10px] font-black uppercase tracking-[0.3em]">Drag Items Here to Layer Your Style</p>
                    </div>
                )}

                {items.map((item) => (
                    <div
                        key={item.id}
                        style={{
                            position: 'absolute',
                            left: item.x,
                            top: item.y,
                            zIndex: item.z,
                            transform: `scale(${item.scale}) rotate(${item.rotation}deg)`,
                            cursor: 'move'
                        }}
                        className="w-32 h-44 group/item"
                    >
                        <img
                            src={item.image_url}
                            className="w-full h-full object-contain pointer-events-none drop-shadow-2xl"
                        />
                        {/* Minimal Controls */}
                        <div className="absolute -top-4 -right-4 flex gap-1 opacity-0 group-hover/item:opacity-100 transition-opacity">
                            <button
                                onClick={() => setItems(items.filter(i => i.id !== item.id))}
                                className="w-6 h-6 bg-red-500 text-white rounded-full text-xs flex items-center justify-center font-bold"
                            >
                                ×
                            </button>
                        </div>
                    </div>
                ))}

                {/* Floating Guide */}
                <div className="absolute top-8 right-8 bg-black/40 backdrop-blur-md px-4 py-2 rounded-full border border-white/5 text-[8px] font-bold text-gray-400 uppercase tracking-widest pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity">
                    Neural Layering Active
                </div>
            </div>
        </div>
    );
}
