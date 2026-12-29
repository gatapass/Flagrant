shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Decor : lumiere indirecte et neons precalcules par sommet (CUSTOM0), soleil en temps reel par-dessus.
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D emi : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform float emi_k = 0.0;   // texture lumineuse separee (fenetres)
uniform float self_k = 0.0;  // la texture eclaire elle-meme (enseignes)
uniform float relief = 1.0;
uniform float rough_k = 1.0;
uniform float metal = 0.0;
uniform float gloss = 0.6;
uniform vec3 sky_top : source_color = vec3(0.1, 0.1, 0.4);
uniform vec3 sky_hor : source_color = vec3(1.0, 0.5, 0.4);
varying vec3 li;
varying vec3 wp;
void vertex() { li = CUSTOM0.xyz; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec4 t = texture(tex, UV);
	vec3 n3 = texture(nrm, UV).xyz;
	vec2 nn = (n3.xy * 2.0 - 1.0) * relief;
	vec3 dpx = dFdx(VERTEX); vec3 dpy = dFdy(VERTEX);
	vec2 dux = dFdx(UV); vec2 duy = dFdy(UV);
	vec3 N = normalize(NORMAL);
	vec3 p2 = cross(dpy, N); vec3 p1 = cross(N, dpx);
	vec3 T = p2 * dux.x + p1 * duy.x; vec3 B = p2 * dux.y + p1 * duy.y;
	float iv = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
	vec3 nm = normalize(N + (T * nn.x + B * nn.y) * iv);
	NORMAL = nm;
	vec3 tint = pow(COLOR.rgb * 1.6, vec3(2.2));
	float e = COLOR.a * 6.4;
	vec3 alb = t.rgb * tint;
	float r = clamp(n3.z * rough_k, 0.04, 1.0);
	ALBEDO = alb * (1.0 - self_k * min(e, 1.0));
	ROUGHNESS = r;
	METALLIC = metal;
	SPECULAR = 0.5;
	float shade = 1.0 + dot(nn, vec2(0.45, 0.6));
	vec3 rf = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, nm), 0.0)).xyz;
	float fr = mix(0.05, 1.0, pow(1.0 - clamp(dot(nm, VIEW), 0.0, 1.0), 4.0));
	fr = mix(fr, 0.75, metal);
	float up = clamp(rf.y * 1.3 + 0.1, 0.0, 1.0);
	vec3 env = mix(sky_hor, sky_top, up) * 0.55 + li * 0.9;
	vec3 refl = env * fr * gloss * (1.0 - r) * (1.0 - r) * mix(vec3(1.0), alb, metal);
	EMISSION = alb * li * shade * (1.0 - metal * 0.6) + refl + texture(emi, UV).rgb * emi_k + t.rgb * tint * e * self_k;
	AO = 0.0;
	AO_LIGHT_AFFECT = 0.0;
}
