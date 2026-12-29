shader_type sky;
uniform vec3 top : source_color;
uniform vec3 hor : source_color;
uniform vec3 gnd : source_color;
uniform vec3 disc : source_color = vec3(1.0, 0.8, 0.3);
uniform vec3 disc2 : source_color = vec3(1.0, 0.2, 0.5);
uniform vec3 disc_dir = vec3(0.0, 0.12, -1.0);
uniform float disc_k = 0.0;
uniform float stars = 0.0;
uniform float clouds = 0.0;
uniform float k = 1.0;
float h(vec3 p) { p = fract(p * 0.3183 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float n(vec3 x) {
	vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h(i), h(i + vec3(1, 0, 0)), f.x), mix(h(i + vec3(0, 1, 0)), h(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(h(i + vec3(0, 0, 1)), h(i + vec3(1, 0, 1)), f.x), mix(h(i + vec3(0, 1, 1)), h(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = 0.5; float s = 0.0; for (int i = 0; i < 5; i++) { s += a * n(p); p *= 2.03; a *= 0.5; } return s; }
void sky() {
	vec3 d = EYEDIR;
	float y = d.y;
	vec3 c = mix(hor, top, pow(clamp(y * 1.15, 0.0, 1.0), 0.55));
	c = mix(c, hor * 1.12, exp(-abs(y) * 14.0) * 0.6);
	if (y < 0.0) c = mix(hor, gnd, clamp(-y * 5.0, 0.0, 1.0));
	if (stars > 0.0 && y > -0.35) {
		vec3 q = d * 190.0; vec3 id = floor(q);
		float r = h(id + 3.1);
		float tw = 0.75 + 0.25 * sin(TIME * (1.0 + r * 3.0) + r * 40.0);
		float s = step(0.9965, r) * smoothstep(0.5, 0.08, length(fract(q) - 0.5)) * tw;
		c += s * stars * 1.6 * smoothstep(-0.1, 0.35, y) * mix(vec3(1.0), vec3(0.7, 0.85, 1.0), fract(r * 91.0));
		float neb = fbm(d * 3.0 + 4.0) * fbm(d * 7.0);
		c += neb * neb * stars * vec3(0.55, 0.18, 0.8) * 0.9;
	}
	if (disc_k > 0.0) {
		vec3 dd = normalize(disc_dir);
		vec3 rx = normalize(cross(vec3(0, 1, 0), dd)); vec3 ry = cross(dd, rx);
		vec2 uv = vec2(dot(d, rx), dot(d, ry)) / 0.24;
		float f = dot(d, dd);
		if (f > 0.0) {
			float r = length(uv);
			float b = uv.y * 0.5 + 0.5;
			float bars = 1.0;
			if (uv.y < 0.18) { float z = (0.18 - uv.y) * 5.2; bars = smoothstep(0.16 + z * 0.09, 0.22 + z * 0.09, abs(fract(z) - 0.0)); }
			float m = smoothstep(1.0, 0.985, r) * bars;
			c = mix(c, mix(disc2, disc, smoothstep(0.1, 0.85, b)) * 1.35, m * disc_k);
			c += mix(disc2, disc, 0.4) * exp(-max(r - 0.9, 0.0) * 2.4) * 0.34 * disc_k * step(0.0, 1.0);
		}
	}
	if (clouds > 0.0 && y > 0.0) {
		vec3 q = vec3(d.xz / (y + 0.16) * 0.9, TIME * 0.006);
		float a = smoothstep(0.50, 0.80, fbm(q + fbm(q * 1.7) * 0.6));
		vec3 cc = mix(hor * 1.1, vec3(1.0, 0.95, 0.94), 0.55) * mix(0.78, 1.08, fbm(q * 2.2 + 3.0));
		c = mix(c, cc, a * clouds * 0.85 * smoothstep(0.0, 0.16, y));
	}
	COLOR = c * k;
}
