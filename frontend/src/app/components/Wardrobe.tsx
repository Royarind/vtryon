"use client";

import { useState, useEffect } from "react";

interface WardrobeItem {
    image_url: string;
    product_url: string;
    title: string;
}

export default function Wardrobe() {
    const [items, setItems] = useState<WardrobeItem[]>([]);
    const [draggedIndex, setDraggedIndex] = useState<number | null>(null);

    useEffect(() => {
        const fetchCloset = async () => {
            try {
                const res = await fetch("http://localhost:8000/api/closet");
                const data = await res.json();
                if (data.items) {
                    setItems(data.items.slice(0, 10)); // Top 10 items
                }
            } catch (e) {
                console.error("Failed to fetch closet", e);
            }
        };
        fetchCloset();
    }, []);

    // Listen for custom events when a new item is generated
    useEffect(() => {
        const handleNewItem = (e: any) => {
            const newItem: WardrobeItem = e.detail;
            setItems(prev => {
                // Prevent duplicates
                const filtered = prev.filter(item => item.product_url !== newItem.product_url);
                const updated = [newItem, ...filtered].slice(0, 5);
                return updated;
            });
        };
        window.addEventListener("vto-new-item", handleNewItem);
        return () => window.removeEventListener("vto-new-item", handleNewItem);
    }, []);

    const onDragStart = (e: React.DragEvent, index: number) => {
        setDraggedIndex(index);
        e.dataTransfer.effectAllowed = "move";
        // Store product URL and image URL for potential drop on the main try-on zone or moodboard
        e.dataTransfer.setData("product_url", items[index].product_url);
        e.dataTransfer.setData("image_url", items[index].image_url);
    };

    const onDragOver = (e: React.DragEvent, index: number) => {
        e.preventDefault();
        if (draggedIndex === null || draggedIndex === index) return;

        setItems(prev => {
            const updated = [...prev];
            const item = updated.splice(draggedIndex, 1)[0];
            updated.splice(index, 0, item);
            setDraggedIndex(index);
            return updated;
        });
    };

    const onDragEnd = () => {
        setDraggedIndex(null);
    };

    return (
        <div className="w-full max-w-7xl mx-auto px-6 mb-12 animate-in fade-in slide-in-from-top-4 duration-700">
            {/* Stylish Closet Title & Clear Button */}
            <div className="flex items-center justify-between mb-8 px-4">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-[1px] bg-gradient-to-r from-transparent to-cyan-500/50" />
                    <h2 className="text-3xl md:text-4xl font-black italic tracking-[0.2em] text-white/90 uppercase drop-shadow-[0_0_15px_rgba(255,255,255,0.3)]">
                        Closet
                    </h2>
                    <div className="w-12 h-[1px] bg-gradient-to-l from-transparent to-cyan-500/50" />
                </div>
                {items.length > 0 && (
                    <button
                        onClick={async () => {
                            setItems([]);
                            await fetch("http://localhost:8000/api/closet/clear", { method: "POST" });
                        }}
                        className="text-[9px] font-black uppercase tracking-widest text-gray-500 hover:text-red-400 transition-colors border border-white/5 hover:border-red-500/30 px-3 py-1.5 rounded-lg bg-white/5"
                    >
                        Clear Closet
                    </button>
                )}
            </div>

            {/* The Closet Rod - Always Visible */}
            <div className="absolute top-20 left-0 right-0 h-1 bg-gradient-to-r from-transparent via-slate-700 to-transparent rounded-full shadow-[0_0_10px_rgba(255,255,255,0.05)]" />

            {items.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-12 opacity-20 group">
                    <div className="w-12 h-12 mb-4 border-2 border-dashed border-gray-500 rounded-full flex items-center justify-center group-hover:border-cyan-500 transition-colors">
                        <span className="text-gray-500 group-hover:text-cyan-500">+</span>
                    </div>
                    <p className="text-[10px] font-black uppercase tracking-[0.2em] text-gray-500 transition-colors group-hover:text-cyan-500">
                        Your Virtual Closet is Empty
                    </p>
                </div>
            ) : (
                <div className="flex justify-center items-start gap-8 md:gap-12">
                    {items.map((item, index) => (
                        <div
                            key={item.product_url}
                            draggable
                            onDragStart={(e) => onDragStart(e, index)}
                            onDragOver={(e) => onDragOver(e, index)}
                            onDragEnd={onDragEnd}
                            className={`group relative flex flex-col items-center cursor-grab active:cursor-grabbing transition-all duration-300 ${draggedIndex === index ? "opacity-30 scale-95" : "opacity-100"
                                }`}
                        >
                            {/* Metallic Hanger */}
                            <div className="w-12 h-12 relative mb-[-4px] animate-sway-long group-hover:animate-none">
                                <svg viewBox="0 0 100 100" className="w-full h-full text-slate-500 group-hover:text-cyan-400 transition-colors duration-300 drop-shadow-neon-small">
                                    <path
                                        d="M10 80 Q50 20 90 80"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="6"
                                        strokeLinecap="round"
                                    />
                                    <path
                                        d="M50 20 L50 10 Q50 0 60 0"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="6"
                                        strokeLinecap="round"
                                    />
                                </svg>
                            </div>

                            {/* Garment Thumbnail */}
                            <div className="w-20 h-28 md:w-24 md:h-32 rounded-xl overflow-hidden border border-white/10 bg-slate-900/80 shadow-2xl group-hover:border-cyan-500/50 group-hover:shadow-[0_0_20px_rgba(0,242,255,0.2)] transition-all duration-500 animate-sway group-hover:animate-none origin-top">
                                <img
                                    src={item.image_url}
                                    alt={item.title}
                                    className="w-full h-full object-cover transition-transform group-hover:scale-110"
                                />
                                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity flex items-end p-2">
                                    <span className="text-[8px] font-black uppercase tracking-widest text-white truncate w-full">
                                        {item.title}
                                    </span>
                                </div>
                            </div>

                            {/* Drag Indicator */}
                            <div className="mt-2 opacity-0 group-hover:opacity-50 transition-opacity">
                                <div className="flex gap-1">
                                    {[1, 2, 3].map(i => <div key={i} className="w-1 h-1 bg-cyan-500 rounded-full" />)}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
