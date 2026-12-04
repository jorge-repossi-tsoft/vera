export function ErrorScreen({ message }: { message: string }) {
  return (
    <div className="boot-screen">
      <span className="boot-mark warning">!</span>
      <h1>No se pudo abrir el dashboard</h1>
      <p>{message}</p>
      <p className="muted">
        Verifica que la API local esté escuchando en el puerto 8765.
      </p>
    </div>
  );
}
