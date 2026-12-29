shader_type spatial;
render_mode unshaded, shadows_disabled;
void fragment() {
	vec3 c = pow(COLOR.rgb * 1.6, vec3(2.2));
	float e = COLOR.a * 6.4;
	float f = pow(clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 1.6);
	ALBEDO = mix(c * e * 0.62, vec3(1.0) * min(e, 1.4) + c * 0.4, f * 0.55);
}
