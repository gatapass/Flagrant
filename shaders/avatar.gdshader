shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Un seul materiau pour tout le personnage : les couches sont melangees par les couleurs de sommets.
uniform vec3 team : source_color = vec3(1.0, 0.45, 0.1);
uniform vec3 accent : source_color = vec3(1.0, 0.9, 0.3);
uniform vec3 skin : source_color = vec3(0.9, 0.7, 0.55);
uniform vec3 hair : source_color = vec3(0.2, 0.12, 0.08);
uniform vec3 base : source_color = vec3(0.09, 0.09, 0.14);
uniform vec3 white : source_color = vec3(0.86, 0.86, 0.88);
uniform vec3 glow : source_color = vec3(1.0, 0.6, 0.2);
uniform float glow_e = 1.6;
uniform float weave = 1.0;
uniform float near = 0.0; // 1 : bras et arme du joueur, toujours devant le decor
uniform sampler2D grain : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec4 w1;
varying vec3 bp;
varying vec3 bn;
void vertex() {
	w1 = CUSTOM0;
	bp = CUSTOM1.xyz;
	bn = NORMAL;
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	if (near > 0.5) {
		POSITION.z = POSITION.z * 0.06 + POSITION.w * 0.94;
	}
}
void fragment() {
	vec4 w0 = COLOR;
	float gl = w1.x; float bk = w1.y; float hr = w1.z; float bs = w1.w;
	float s = max(dot(w0, vec4(1.0)) + dot(w1, vec4(1.0)), 0.01);
	vec3 c = (team * w0.r + accent * w0.g + skin * w0.b + white * w0.a + glow * gl + vec3(0.018, 0.018, 0.026) * bk + hair * hr + base * bs) / s;
	vec3 an = abs(normalize(bn)); an = pow(an, vec3(4.0)); an /= an.x + an.y + an.z;
	vec4 g = texture(grain, bp.zy * 5.0) * an.x + texture(grain, bp.xz * 5.0) * an.y + texture(grain, bp.xy * 5.0) * an.z;
	float cloth = clamp((w0.r + w0.g + bs) / s, 0.0, 1.0) * weave;
	float ao = UV.x;
	c *= mix(1.0, 0.72 + 0.5 * g.r, 0.35 + 0.65 * cloth);
	c = mix(c, c * vec3(0.96, 0.62, 0.55), w0.b * (1.0 - ao) * 0.9);
	ALBEDO = c * mix(0.5, 1.0, ao);
	ROUGHNESS = clamp(mix(0.42 + 0.3 * g.g, 0.72, cloth) - bk * 0.22 + w0.b * 0.1, 0.12, 1.0);
	METALLIC = bk * 0.15;
	SPECULAR = 0.5;
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	EMISSION = glow * gl * glow_e + c * fr * 0.35;
	AO = mix(0.55, 1.0, ao);
}
