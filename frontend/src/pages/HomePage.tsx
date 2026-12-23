import UploadPage from '../components/UploadPage';
import PageTitle from '../components/PageTitle';

export default function HomePage() {
  return (
    <>
      <PageTitle title="Choose a photo" />
      <main 
        className="min-h-[calc(100vh-73px)]"
        role="main"
        aria-label="Image upload and segmentation"
      >
        <UploadPage />
      </main>
    </>
  );
}
