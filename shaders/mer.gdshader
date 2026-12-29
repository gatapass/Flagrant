shader_type spatial;
render_mode unshaded, cull_disabled;
uniform vec3 hor : source_color;
uniform vec3 deep : source_color = vec3(0.05, 0.03, 0.20);
uniform vec3 disc : source_color;
uniform vec3 dd = vec3(0.0, 0.1, -1.0);
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float wv(vec2 p, float t) { return sin(p.x * 0.31 + t) * 0.5 + sin(p.y * 0.43 - t * 1.2 + p.x * 0.17) * 0.5 + sin((p.x + p.y) * 0.83 + t * 1.7) * 0.28 + sin((p.x * 1.7 - p.y * 1.3) + t * 2.3) * 0.16; }
void fragment() {
	float t = TIME * 0.8; float e = 0.3;
	float a = wv(w.xz, t); vec3 n = normalize(vec3(a - wv(w.xz + vec2(e, 0), t), 1.6, a - wv(w.xz + vec2(0, e), t)));
	vec3 v = normalize(CAMERA_POSITION_WORLD - w);
	float dist = length(CAMERA_POSITION_WORLD - w);
	n = normalize(mix(n, vec3(0, 1, 0), clamp(dist / 420.0, 0.0, 0.85)));
	float fr = pow(1.0 - max(dot(n, v), 0.0), 3.0);
	vec3 r = reflect(-v, n);
	float sp = pow(max(dot(r, normalize(dd)), 0.0), 60.0);
	ALBEDO = mix(deep, hor, fr * 0.75) * (0.85 + 0.22 * a) + disc * sp * 1.8 + disc * pow(max(dot(r, normalize(dd)), 0.0), 7.0) * 0.18 + smoothstep(0.95, 1.4, a) * 0.05;
	ALBEDO = mix(ALBEDO, hor, smoothstep(140.0, 460.0, dist));
}
