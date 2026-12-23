import MetalKit
import SwiftUI
import TerpCore

/// The five bars of the mark, grown into a horizon. Three rows of them, one behind the other; they stand up where your voice is.
/// The shader is compiled when the app starts, so building the app needs no Metal toolchain.
struct Field: NSViewRepresentable {
    var levels: Levels
    var mood: Mark.Mood
    var speaking: Bool
    @Environment(\.accessibilityReduceMotion) private var still

    func makeCoordinator() -> Painter { Painter() }
    func makeNSView(context: Context) -> MTKView {
        let v = MTKView(frame: .zero, device: context.coordinator.device)
        v.delegate = context.coordinator
        v.colorPixelFormat = .bgra8Unorm
        v.layer?.isOpaque = false
        v.clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        v.framebufferOnly = false               // drawn by a compute pass: a render pass alone reserves some 280 MB on a big GPU
        v.setAccessibilityElement(false)
        return v
    }
    func updateNSView(_ v: MTKView, context: Context) {
        let p = context.coordinator
        p.levels = levels; p.mood = mood; p.speaking = speaking; p.still = still
        v.preferredFramesPerSecond = still ? 10 : mood == .off && !speaking ? 30 : 60
    }

    final class Painter: NSObject, MTKViewDelegate {
        nonisolated(unsafe) static var always = false       // for the pictures, where windows lie on top of each other
        nonisolated(unsafe) static var plain = false        // no glass
        let device = MTLCreateSystemDefaultDevice()
        var levels: Levels?, mood = Mark.Mood.off, speaking = false, still = false
        private lazy var queue = device?.makeCommandQueue()
        private var pipe: MTLComputePipelineState?
        private var bands = [Float](repeating: 0, count: Levels.count), work: Float = 0, live: Float = 0, tone = SIMD3<Float>(0.714, 1, 0.231), time: Float = 0, last = CACurrentMediaTime()

        override init() {
            super.init()
            guard let device, let lib = try? device.makeLibrary(source: Self.code, options: nil) else { return }
            pipe = lib.makeFunction(name: "field").flatMap { try? device.makeComputePipelineState(function: $0) }
        }

        func mtkView(_ v: MTKView, drawableSizeWillChange s: CGSize) {}
        func draw(in v: MTKView) {
            guard Self.always || v.window?.occlusionState.contains(.visible) == true else { last = CACurrentMediaTime(); return }       // nobody sees it
            guard let pipe, let to = v.currentDrawable, let b = queue?.makeCommandBuffer(), let e = b.makeComputeCommandEncoder() else { return }
            let now = CACurrentMediaTime(), dt = Float(min(0.1, now - last)); last = now
            if !still { time += dt }
            let heard = levels?.now ?? []
            for i in bands.indices {
                var aim = mood == .on && i < heard.count ? heard[i] : 0
                if speaking { aim = 0.3 + 0.3 * abs(sin(time * 5.1 + Float(i) * 0.8)) + 0.2 * abs(sin(time * 7.7 - Float(i) * 0.5)) }
                bands[i] += (aim - bands[i]) * min(1, dt * (aim > bands[i] ? 18 : 6))
            }
            let ease = min(1, dt * 4)
            work += ((mood == .working ? 1 : 0) - work) * ease
            live += ((mood == .off ? 0 : 1) - live) * ease
            let want: SIMD3<Float> = mood == .ask ? [1, 0.71, 0.271] : mood == .broken ? [1, 0.478, 0.42] : [0.714, 1, 0.231]
            tone += (want - tone) * ease
            var u: [Float] = [Float(v.drawableSize.width), Float(v.drawableSize.height), Float(v.window?.backingScaleFactor ?? 2), time, work, live, tone.x, tone.y, tone.z] + bands
            e.setComputePipelineState(pipe)
            e.setBytes(&u, length: u.count * 4, index: 0)
            e.setTexture(to.texture, index: 0)
            e.dispatchThreads(MTLSize(width: to.texture.width, height: to.texture.height, depth: 1), threadsPerThreadgroup: MTLSize(width: pipe.threadExecutionWidth, height: pipe.maxTotalThreadsPerThreadgroup / pipe.threadExecutionWidth, depth: 1))
            e.endEncoding(); b.present(to); b.commit()
        }

        static let code = """
        #include <metal_stdlib>
        using namespace metal;
        float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
        float wave(float x) { float i = floor(x), f = fract(x); f = f * f * (3 - 2 * f); return mix(hash(i), hash(i + 1), f); }

        // Where a voice stands on the horizon: the low tones in the middle, the high ones out to both sides.
        float voice(constant float *b, float x) {
            float at = clamp(abs(x) * 1.35, 0.0, 1.0) * 22.0;
            int i = int(at);
            return mix(b[i], b[min(i + 1, 23)], fract(at)) * smoothstep(1.0, 0.25, abs(x));
        }

        kernel void field(texture2d<float, access::write> out [[texture(0)]], constant float *u [[buffer(0)]], uint2 cell [[thread_position_in_grid]]) {
            float2 px = float2(cell) + 0.5;
            float2 size = float2(u[0], u[1]);
            float s = u[2], t = u[3], work = u[4], live = u[5];
            float3 tone = float3(u[6], u[7], u[8]);
            constant float *b = u + 9;
            float2 p = px / s, all = size / s;
            float ground = all.y * 0.80;
            float3 color = float3(0); float alpha = 0;
            for (int k = 0; k < 3; k++) {                       // the far row first
                float far = float(2 - k);
                float step = 15.0 - far * 3.5, half_ = (4.6 - far * 1.25) * 0.5;
                float y0 = ground - far * 17.0;
                float mid = all.x * 0.5;
                for (int n = -1; n <= 1; n++) {
                    float i = floor((p.x - mid) / step + 0.5) + float(n);
                    float x = i * step + mid, w = (x - mid) / mid;
                    float idle = 0.13 + 0.36 * wave(i * 0.21 + t * (0.16 + far * 0.05) + far * 31.0) * (0.65 + 0.35 * sin(i * 0.13 - t * 0.5));
                    float roll = work * 0.36 * pow(0.5 + 0.5 * sin(i * 0.17 - t * 3.6 + far), 3.0);
                    float v = voice(b, w * (1.0 + far * 0.12)) * (1.0 - far * 0.22) * (0.72 + 0.5 * hash(i + far * 7.0));
                    float lift = idle * mix(0.80, 1.0, live) + roll + v;
                    lift *= mix(0.35, 1.0, smoothstep(1.05, 0.35, abs(w)));
                    float tall = max(half_ * 2.0, lift * all.y * 0.60);
                    float2 q = float2(p.x - x, p.y - (y0 - tall * 0.5));
                    float d = length(float2(q.x, max(abs(q.y) - (tall * 0.5 - half_), 0.0))) - half_;
                    float body = 1.0 - smoothstep(-0.6, 0.6 + far * 0.5, d);
                    float up = clamp((y0 - p.y) / max(tall, 1.0), 0.0, 1.0);
                    float pass = fract(t / 11.0) * 3.0 - 1.5;                // at rest, a light goes along the horizon now and then
                    float glint = (1.0 - live) * 0.55 * exp(-pow((w - pass - far * 0.10) * 4.5, 2.0));
                    float hot = clamp(v * 1.7 + roll * 1.6 + glint, 0.0, 1.0);
                    float3 rest = mix(float3(0.215, 0.240, 0.180), tone * 0.50, live * 0.55 + 0.10);
                    float3 c = mix(rest * (0.45 + 0.75 * up), mix(tone * 0.7, mix(tone, float3(1), 0.25), up), hot);
                    c *= 1.0 - far * 0.30;
                    color = mix(color, c, body); alpha = max(alpha, body);
                    float glow = exp(-max(d, 0.0) * 0.085) * hot * 0.24 * (1.0 - far * 0.3) * (1.0 - smoothstep(0.7, 1.5, abs(q.x) / step));
                    color += tone * glow; alpha = max(alpha, glow);
                    // what stands on the ground is seen in it, faintly
                    float2 r = float2(q.x, (2.0 * y0 - p.y) - (y0 - tall * 0.5));
                    float dr = length(float2(r.x, max(abs(r.y) - (tall * 0.5 - half_), 0.0))) - half_;
                    float seen = (1.0 - smoothstep(-0.8, 1.4, dr)) * step_(p.y, y0) * exp(-(p.y - y0) * 0.055) * 0.22;
                    if (k == 2) { color += c * seen; alpha = max(alpha, seen); }
                }
            }
            float edge = smoothstep(0.0, 0.12, p.x / all.x) * smoothstep(1.0, 0.88, p.x / all.x) * smoothstep(1.0, 0.92, p.y / all.y) * smoothstep(0.0, 0.16, p.y / all.y);
            color += (hash(dot(px, float2(1.0, 57.0))) - 0.5) / 255.0;
            out.write(float4(clamp(color * edge, 0.0, 1.0), clamp(alpha, 0.0, 1.0) * edge), cell);
        }
        """.replacingOccurrences(of: "using namespace metal;", with: "using namespace metal;\nstatic inline float step_(float a, float b) { return a > b ? 1.0 : 0.0; }")
    }
}
