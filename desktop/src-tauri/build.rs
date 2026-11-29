// Os comandos do app precisam ser declarados: a página vem do servidor, e só o que está em capabilities/ pode ser chamado.
fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&["versao", "baixar_atualizacao", "progresso_atualizacao", "instalar_atualizacao_baixada"]),
    ))
    .expect("não foi possível preparar o app");
}
