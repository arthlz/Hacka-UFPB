import type { ClassroomContext } from "../types/domain";

export const dynamic = "force-dynamic";

export default async function Home() {
  let rooms: ClassroomContext[] = [];
  try {
    const response = await fetch("http://127.0.0.1:8000/api/classrooms", {cache: "no-store"});
    if (response.ok) rooms = (await response.json()).items;
  } catch { /* O backend pode estar iniciando. */ }
  return <>
    <h1>Simulador Agêntico de Sala de Aula</h1>
    <h2>Salas disponíveis</h2>
    {rooms.length ? <ul>{rooms.map(room => <li key={room.id}>{room.name} · {room.student_count} alunos · {room.duration_minutes} min</li>)}</ul> : <p>Aguardando a API local.</p>}
    <a href="http://localhost:8000/docs">Abrir a API interativa</a>
  </>;
}
