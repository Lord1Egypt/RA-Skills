package main

import (
	"archive/tar"
	"compress/gzip"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

func main() {
	if len(os.Args) != 7 {
		fmt.Fprintln(os.Stderr, "usage: go run scripts/package-linux.go <multi|single> <app> <raw_version> <wake_output> <wake_profile> <wake_build_dir>")
		os.Exit(2)
	}
	mode, app, raw, wakeOutput, wakeProfile, wakeBuildDir := os.Args[1], os.Args[2], os.Args[3], os.Args[4], os.Args[5], os.Args[6]
	must(os.MkdirAll("release", 0o755))
	for _, arch := range arches(mode, wakeProfile, wakeBuildDir, "linux") {
		srcDir := wakeOutput
		if mode != "single" {
			srcDir = filepath.Join(wakeOutput, "linux-"+arch)
		}
		prefix := filepath.Join("release", app+"-"+raw+"-linux-"+arch)
		copyFirst(prefix+".deb", srcDir, "*.deb.signed", "*.signed.deb", "*.deb")
		copyFirst(prefix+".rpm", srcDir, "*.rpm.signed", "*.signed.rpm", "*.rpm")
		copyFirst(prefix+".pkg.tar.zst", srcDir, "*.pkg.tar.zst.signed", "*.signed.pkg.tar.zst", "*.pkg.tar.zst")
		copyFirst(prefix+".xbps", srcDir, "*.xbps.signed", "*.signed.xbps", "*.xbps")
		copyFirst(prefix+".AppImage", srcDir, "*.AppImage.signed", "*.signed.AppImage", "*.AppImage")

		artDir := filepath.Join(wakeBuildDir, wakeProfile, "linux-"+arch, "artifacts")
		if isFile(filepath.Join(artDir, app)) {
			out := filepath.Join("release", fmt.Sprintf("updater-%s-%s-linux-%s.tar.gz", app, raw, arch))
			must(tarGz(out, artDir, app))
		}
	}
}

func arches(mode, profile, buildDir, goos string) []string {
	all := []string{"amd64", "arm64"}
	if mode != "single" {
		return all
	}
	switch {
	case strings.HasSuffix(profile, "-amd64"):
		return []string{"amd64"}
	case strings.HasSuffix(profile, "-arm64"):
		return []string{"arm64"}
	}
	var found []string
	for _, a := range all {
		if st, err := os.Stat(filepath.Join(buildDir, profile, goos+"-"+a, "artifacts")); err == nil && st.IsDir() {
			found = append(found, a)
		}
	}
	if len(found) == 0 {
		return all
	}
	return found
}

func copyFirst(dst, dir string, patterns ...string) {
	for _, pat := range patterns {
		matches, _ := filepath.Glob(filepath.Join(dir, pat))
		for _, src := range matches {
			st, err := os.Stat(src)
			if err != nil || st.IsDir() {
				continue
			}
			in, err := os.Open(src)
			must(err)
			out, err := os.Create(dst)
			must(err)
			_, err = io.Copy(out, in)
			in.Close()
			must(out.Close())
			must(err)
			return
		}
	}
}

func tarGz(dst, dir, name string) error {
	src := filepath.Join(dir, name)
	st, err := os.Stat(src)
	if err != nil {
		return err
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	f, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer f.Close()
	gz := gzip.NewWriter(f)
	tw := tar.NewWriter(gz)
	if err := tw.WriteHeader(&tar.Header{Name: name, Mode: int64(st.Mode().Perm()), Size: st.Size(), ModTime: st.ModTime(), Typeflag: tar.TypeReg}); err != nil {
		return err
	}
	if _, err := io.Copy(tw, in); err != nil {
		return err
	}
	if err := tw.Close(); err != nil {
		return err
	}
	return gz.Close()
}

func isFile(p string) bool {
	st, err := os.Stat(p)
	return err == nil && !st.IsDir()
}

func must(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
