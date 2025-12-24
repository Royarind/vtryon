import * as React from 'react';

declare global {
    namespace JSX {
        interface IntrinsicElements {
            'model-viewer': React.DetailedHTMLProps<React.HTMLAttributes<HTMLElement> & {
                src?: string;
                alt?: string;
                'camera-controls'?: boolean;
                'auto-rotate'?: boolean;
                'shadow-intensity'?: string;
                'environment-image'?: string;
                'exposure'?: string;
                'ar'?: boolean;
                'ar-modes'?: string;
                'poster'?: string;
                'loading'?: string;
                'reveal'?: string;
                'camera-orbit'?: string;
                'field-of-view'?: string;
                'min-camera-orbit'?: string;
                'max-camera-orbit'?: string;
                'min-field-of-view'?: string;
                'max-field-of-view'?: string;
                'interaction-prompt'?: string;
                'interaction-prompt-style'?: string;
                'interaction-prompt-threshold'?: string;
                'shadow-softness'?: string;
                'animation-name'?: string;
                'animation-crossfade-duration'?: string;
                'autoplay'?: boolean;
            }, HTMLElement>;
        }
    }

    namespace React {
        namespace JSX {
            interface IntrinsicElements {
                'model-viewer': React.DetailedHTMLProps<React.HTMLAttributes<HTMLElement> & {
                    src?: string;
                    alt?: string;
                    'camera-controls'?: boolean;
                    'auto-rotate'?: boolean;
                    'shadow-intensity'?: string;
                    'environment-image'?: string;
                    'exposure'?: string;
                    'ar'?: boolean;
                    'ar-modes'?: string;
                    'poster'?: string;
                    'loading'?: string;
                    'reveal'?: string;
                    'camera-orbit'?: string;
                    'field-of-view'?: string;
                    'min-camera-orbit'?: string;
                    'max-camera-orbit'?: string;
                    'min-field-of-view'?: string;
                    'max-field-of-view'?: string;
                    'interaction-prompt'?: string;
                    'interaction-prompt-style'?: string;
                    'interaction-prompt-threshold'?: string;
                    'shadow-softness'?: string;
                    'animation-name'?: string;
                    'animation-crossfade-duration'?: string;
                    'autoplay'?: boolean;
                }, HTMLElement>;
            }
        }
    }
}
