import { pushDataLayerEvent } from '../lib/dataLayer'

type Props = {
  src: string
  alt: string
}

export function ProductImage({ src, alt }: Props) {
  return (
    <div
      data-track-id="product-image-main"
      data-track-type="image"
      data-track-zone="product-detail-left-panel"
      className="overflow-hidden rounded-lg border border-slate-200 bg-white"
      onMouseEnter={() =>
        pushDataLayerEvent({
          event_type: 'image_hover',
          track_id: 'product-image-main',
          track_type: 'image',
          track_zone: 'product-detail-left-panel',
        })
      }
    >
      <img src={src} alt={alt} className="aspect-square w-full object-cover" />
    </div>
  )
}
