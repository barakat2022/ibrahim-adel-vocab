import { Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import EmptyState from "./components/EmptyState";
import NotebookPage from "./pages/NotebookPage";
import WordPage from "./pages/WordPage";
import VideosPage from "./pages/VideosPage";
import VideoPage from "./pages/VideoPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<NotebookPage />} />
        <Route path="words/:lemma" element={<WordPage />} />
        <Route path="videos" element={<VideosPage />} />
        <Route path="videos/:videoId" element={<VideoPage />} />
        <Route
          path="*"
          element={<EmptyState title="Page not found" body="The link you followed does not exist." />}
        />
      </Route>
    </Routes>
  );
}
