fn main() {
    let source = "../../components/audio_dsp";
    println!("cargo:rerun-if-changed={source}/iir_design.c");
    println!("cargo:rerun-if-changed={source}/include/iir_design.h");
    cc::Build::new()
        .file(format!("{source}/iir_design.c"))
        .include(format!("{source}/include"))
        .compile("fornaxx_iir");
    tauri_build::build();
}
