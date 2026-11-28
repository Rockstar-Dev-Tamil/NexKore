export type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { tone?: 'primary' | 'quiet' };
export function Button({tone='quiet',className='',...props}:ButtonProps) { return <button className={`button ${tone==='primary'?'button-primary':''} ${className}`} {...props}/> }
