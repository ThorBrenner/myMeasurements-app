import { useEffect, useState } from "react";

/** Thumbnail of a chosen photo, to check the framing before sending it. */
export const PhotoPreview = ({ file }: { file: File }) => {
  const [url, setUrl] = useState<string>();

  useEffect(() => {
    const next = URL.createObjectURL(file);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [file]);

  return <img src={url} alt="Chosen photo" className="h-56 mx-auto rounded-lg object-contain" />;
};
